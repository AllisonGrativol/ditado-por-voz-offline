"""Núcleo do Ditado por Voz Offline.

Analisa arquivos WAV com a biblioteca padrão (módulo ``wave``), detecta
trechos de fala por energia do sinal, segmenta pelas pausas e monta uma
transcrição estruturada com timestamps.

Transcrição de verdade (transformar fala em palavras) exige um motor de
reconhecimento de fala. Este MVP NÃO embute um modelo desses: ele aceita um
comando externo configurado pelo usuário (``--backend-cmd`` ou variável de
ambiente ``DITADO_BACKEND_CMD``) e, sem backend, marca cada trecho de fala
detectado com um marcador honesto em vez de inventar palavras.
"""
from __future__ import annotations

import json
import math
import os
import re
import shlex
import struct
import subprocess
from dataclasses import asdict, dataclass, field

MARCADOR_SEM_BACKEND = "[trecho de fala detectado — configure um backend de transcrição]"


@dataclass
class Segmento:
    inicio: float
    fim: float
    texto: str = MARCADOR_SEM_BACKEND
    energia_media: float = 0.0
    pico: float = 0.0

    @property
    def duracao(self) -> float:
        return round(self.fim - self.inicio, 3)

    def para_dict(self) -> dict:
        d = asdict(self)
        d["duracao"] = self.duracao
        d["inicio"] = round(self.inicio, 3)
        d["fim"] = round(self.fim, 3)
        d["energia_media"] = round(self.energia_media, 4)
        d["pico"] = round(self.pico, 4)
        return d


@dataclass
class AnaliseAudio:
    arquivo: str
    duracao_segundos: float
    canais: int
    taxa_amostragem_hz: int
    bits_por_amostra: int
    total_quadros: int
    segmentos: list = field(default_factory=list)

    def para_dict(self) -> dict:
        return {
            "arquivo": self.arquivo,
            "duracao_segundos": round(self.duracao_segundos, 3),
            "canais": self.canais,
            "taxa_amostragem_hz": self.taxa_amostragem_hz,
            "bits_por_amostra": self.bits_por_amostra,
            "total_quadros": self.total_quadros,
            "segmentos": [s.para_dict() for s in self.segmentos],
        }


def _decodificar_amostras(bruto: bytes, largura: int, canais: int) -> list[float]:
    """Converte os bytes do WAV em amostras mono normalizadas entre -1 e 1."""
    if largura == 1:  # 8 bits é sem sinal
        valores = [(b - 128) / 128.0 for b in bruto]
    elif largura == 2:
        n = len(bruto) // 2
        valores = [v / 32768.0 for v in struct.unpack(f"<{n}h", bruto[: n * 2])]
    elif largura == 3:
        valores = []
        for i in range(0, len(bruto) - 2, 3):
            v = int.from_bytes(bruto[i : i + 3], "little", signed=True)
            valores.append(v / 8388608.0)
    elif largura == 4:
        n = len(bruto) // 4
        valores = [v / 2147483648.0 for v in struct.unpack(f"<{n}i", bruto[: n * 4])]
    else:
        raise ValueError(f"Largura de amostra não suportada: {largura} bytes")
    if canais > 1:  # mistura os canais tirando a média de cada quadro
        mono = []
        for i in range(0, len(valores) - canais + 1, canais):
            mono.append(sum(valores[i : i + canais]) / canais)
        return mono
    return valores


def analisar_wav(caminho: str, limiar: float | None = None,
                 pausa_minima: float = 0.4, janela_ms: int = 50) -> AnaliseAudio:
    """Analisa um WAV e detecta os trechos com som (fala) separados por pausas.

    ``limiar`` é a energia RMS mínima (0 a 1) para uma janela contar como
    fala. Se for ``None``, usa 10% da maior energia encontrada (mínimo 0.01).
    Pausas menores que ``pausa_minima`` segundos não separam segmentos.
    """
    import wave

    if not os.path.isfile(caminho):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")
    try:
        with wave.open(caminho, "rb") as wav:
            canais = wav.getnchannels()
            largura = wav.getsampwidth()
            taxa = wav.getframerate()
            quadros = wav.getnframes()
            bruto = wav.readframes(quadros)
    except (wave.Error, EOFError) as erro:
        raise ValueError(f"Não foi possível ler como WAV: {caminho} ({erro})") from erro

    amostras = _decodificar_amostras(bruto, largura, canais)
    duracao = quadros / taxa if taxa else 0.0

    tamanho_janela = max(1, int(taxa * janela_ms / 1000))
    energias: list[tuple[float, float, float]] = []  # (rms, pico, inicio_s)
    for i in range(0, len(amostras), tamanho_janela):
        trecho = amostras[i : i + tamanho_janela]
        if not trecho:
            continue
        rms = math.sqrt(sum(v * v for v in trecho) / len(trecho))
        pico = max(abs(v) for v in trecho)
        energias.append((rms, pico, i / taxa))

    if limiar is None:
        maior = max((e[0] for e in energias), default=0.0)
        limiar = max(0.01, maior * 0.10)

    # Agrupa janelas com som, juntando trechos separados por pausa curta.
    segmentos: list[Segmento] = []
    atual: dict | None = None
    for rms, pico, inicio in energias:
        fim_janela = inicio + janela_ms / 1000.0
        if rms >= limiar:
            if atual is None:
                atual = {"inicio": inicio, "fim": fim_janela, "soma": rms,
                         "n": 1, "pico": pico}
            elif inicio - atual["fim"] <= pausa_minima:
                atual["fim"] = fim_janela
                atual["soma"] += rms
                atual["n"] += 1
                atual["pico"] = max(atual["pico"], pico)
            else:
                segmentos.append(_fechar(atual))
                atual = {"inicio": inicio, "fim": fim_janela, "soma": rms,
                         "n": 1, "pico": pico}
    if atual is not None:
        segmentos.append(_fechar(atual))
    # Descarta cliques muito curtos (menos de 0,15 s).
    segmentos = [s for s in segmentos if s.duracao >= 0.15]

    return AnaliseAudio(
        arquivo=os.path.basename(caminho),
        duracao_segundos=duracao,
        canais=canais,
        taxa_amostragem_hz=taxa,
        bits_por_amostra=largura * 8,
        total_quadros=quadros,
        segmentos=segmentos,
    )


def _fechar(atual: dict) -> Segmento:
    return Segmento(
        inicio=round(atual["inicio"], 3),
        fim=round(atual["fim"], 3),
        energia_media=atual["soma"] / atual["n"],
        pico=atual["pico"],
    )


def executar_backend(comando: str, caminho_audio: str, timeout: int = 300) -> str:
    """Executa o comando externo de transcrição configurado pelo usuário.

    O comando pode conter ``{arquivo}`` (substituído pelo caminho do WAV);
    sem o marcador, o caminho é acrescentado ao final. O texto transcrito
    deve sair no stdout do comando.
    """
    partes = shlex.split(comando)
    if not partes:
        raise ValueError("Comando de backend vazio.")
    if any("{arquivo}" in p for p in partes):
        partes = [p.replace("{arquivo}", caminho_audio) for p in partes]
    else:
        partes.append(caminho_audio)
    try:
        resultado = subprocess.run(partes, capture_output=True, text=True,
                                   timeout=timeout)
    except FileNotFoundError as erro:
        raise RuntimeError(
            f"Backend não encontrado: {partes[0]}. Confira o --backend-cmd."
        ) from erro
    except subprocess.TimeoutExpired as erro:
        raise RuntimeError(f"Backend demorou mais de {timeout}s e foi interrompido.") from erro
    if resultado.returncode != 0:
        detalhe = (resultado.stderr or "").strip()[:500]
        raise RuntimeError(f"Backend falhou (código {resultado.returncode}): {detalhe}")
    texto = resultado.stdout.strip()
    if not texto:
        raise RuntimeError("Backend rodou, mas não devolveu texto no stdout.")
    return texto


def transcrever(caminho: str, backend_cmd: str | None = None,
                limiar: float | None = None, pausa_minima: float = 0.4) -> dict:
    """Pipeline completo: analisa o WAV e transcreve (com backend, se houver)."""
    analise = analisar_wav(caminho, limiar=limiar, pausa_minima=pausa_minima)
    comando = backend_cmd or os.environ.get("DITADO_BACKEND_CMD") or None
    resultado = analise.para_dict()
    if comando:
        texto = executar_backend(comando, caminho)
        resultado["backend"] = comando
        resultado["texto"] = formatar_ditado(texto) if texto else texto
        # O texto do backend cobre o áudio inteiro; os segmentos continuam
        # valendo como mapa de onde há fala.
        for seg in resultado["segmentos"]:
            seg["texto"] = MARCADOR_SEM_BACKEND.replace(
                "configure um backend de transcrição",
                "texto completo do backend no campo 'texto'")
    else:
        resultado["backend"] = None
        resultado["texto"] = "\n".join(
            f"[{formatar_timestamp(s['inicio'])}] {s['texto']}"
            for s in resultado["segmentos"]
        )
        resultado["aviso"] = (
            "Nenhum backend de transcrição configurado: os trechos de fala "
            "foram detectados e marcados com timestamps, mas as palavras não "
            "foram reconhecidas. Configure --backend-cmd ou a variável "
            "DITADO_BACKEND_CMD com um motor de fala local da sua escolha."
        )
    return resultado


# --------------------------------------------------------------------------
# Formatação de texto ditado (comandos falados de pontuação)
# --------------------------------------------------------------------------

_COMANDOS = [
    (r"ponto de interrogação", "?"),
    (r"ponto de exclamação", "!"),
    (r"ponto e vírgula", ";"),
    (r"ponto final", "."),
    (r"dois pontos", ":"),
    (r"nova linha|quebra de linha", "\n"),
    (r"novo parágrafo", "\n\n"),
    (r"abre aspas", "“"),
    (r"fecha aspas", "”"),
    (r"abre parênteses|abre parêntese", "("),
    (r"fecha parênteses|fecha parêntese", ")"),
    (r"vírgula|virgula", ","),
    (r"ponto", "."),
]


def formatar_ditado(texto: str) -> str:
    """Transforma texto ditado cru em texto pontuado e capitalizado.

    Exemplo: "bom dia vírgula tudo bem ponto de interrogação nova linha
    estou bem ponto" vira "Bom dia, tudo bem?\\nEstou bem."
    """
    resultado = " " + texto.strip() + " "
    for padrao, substituicao in _COMANDOS:
        resultado = re.sub(rf"\s+\b(?:{padrao})\b\s*", f"{substituicao} ",
                           resultado, flags=re.IGNORECASE)
    resultado = resultado.strip()
    resultado = re.sub(r"\s+([,.;:!?%”\)])", r"\1", resultado)
    resultado = re.sub(r"([“\(])\s+", r"\1", resultado)
    resultado = re.sub(r"[ \t]+", " ", resultado)
    resultado = re.sub(r" *\n *", "\n", resultado)
    # Capitaliza o início do texto e depois de . ! ? e de quebra de linha.
    resultado = re.sub(r"(^|[.!?]\s+|\n+)([a-zà-ÿ])",
                       lambda m: m.group(1) + m.group(2).upper(), resultado)
    return resultado


# --------------------------------------------------------------------------
# Exportação
# --------------------------------------------------------------------------

def formatar_timestamp(segundos: float, srt: bool = False) -> str:
    total_ms = int(round(segundos * 1000))
    h, resto = divmod(total_ms, 3600000)
    m, resto = divmod(resto, 60000)
    s, ms = divmod(resto, 1000)
    separador = "," if srt else "."
    return f"{h:02d}:{m:02d}:{s:02d}{separador}{ms:03d}"


def exportar(resultado: dict, formato: str) -> str:
    """Gera o conteúdo da transcrição em txt, srt ou json."""
    formato = formato.lower()
    if formato == "json":
        return json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    if formato == "srt":
        linhas = []
        segmentos = resultado.get("segmentos", [])
        if resultado.get("backend") and resultado.get("texto"):
            fim = resultado.get("duracao_segundos", 0) or 1
            return (f"1\n{formatar_timestamp(0, srt=True)} --> "
                    f"{formatar_timestamp(fim, srt=True)}\n{resultado['texto']}\n")
        for i, seg in enumerate(segmentos, start=1):
            linhas.append(
                f"{i}\n{formatar_timestamp(seg['inicio'], srt=True)} --> "
                f"{formatar_timestamp(seg['fim'], srt=True)}\n{seg['texto']}\n"
            )
        return "\n".join(linhas)
    if formato == "txt":
        cabecalho = [
            f"Arquivo: {resultado.get('arquivo', '')}",
            f"Duração: {resultado.get('duracao_segundos', 0):.2f}s | "
            f"Canais: {resultado.get('canais', '?')} | "
            f"Taxa: {resultado.get('taxa_amostragem_hz', '?')} Hz",
            f"Backend: {resultado.get('backend') or 'nenhum (só detecção de trechos)'}",
            "",
        ]
        if resultado.get("backend") and resultado.get("texto"):
            corpo = [resultado["texto"]]
        else:
            corpo = [
                f"[{formatar_timestamp(s['inicio'])} --> "
                f"{formatar_timestamp(s['fim'])}] {s['texto']}"
                for s in resultado.get("segmentos", [])
            ] or ["(nenhum trecho de fala detectado)"]
        if resultado.get("aviso"):
            corpo += ["", f"Aviso: {resultado['aviso']}"]
        return "\n".join(cabecalho + corpo) + "\n"
    raise ValueError(f"Formato não suportado: {formato} (use txt, srt ou json)")
