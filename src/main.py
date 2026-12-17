#!/usr/bin/env python3
"""CLI do Ditado por Voz Offline (somente biblioteca padrão do Python 3).

Comandos:
  analisar     mostra duração, canais, taxa e trechos de fala de um WAV
  transcrever  gera transcrição .txt/.srt/.json com timestamps
  formatar     pontua texto ditado ("ponto", "vírgula", "nova linha"...)
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ditado  # noqa: E402


def _salvar_ou_imprimir(conteudo: str, saida: str | None) -> None:
    if saida:
        with open(saida, "w", encoding="utf-8") as f:
            f.write(conteudo)
        print(f"Salvo em: {saida}")
    else:
        print(conteudo, end="" if conteudo.endswith("\n") else "\n")


def cmd_analisar(args: argparse.Namespace) -> int:
    analise = ditado.analisar_wav(args.arquivo, limiar=args.limiar,
                                  pausa_minima=args.pausa_minima)
    if args.json:
        print(json.dumps(analise.para_dict(), ensure_ascii=False, indent=2))
        return 0
    print(f"Arquivo: {analise.arquivo}")
    print(f"Duração: {analise.duracao_segundos:.2f}s | Canais: {analise.canais} | "
          f"Taxa: {analise.taxa_amostragem_hz} Hz | "
          f"Bits/amostra: {analise.bits_por_amostra}")
    print(f"Trechos de fala detectados: {len(analise.segmentos)}")
    for i, seg in enumerate(analise.segmentos, start=1):
        print(f"  {i}. [{ditado.formatar_timestamp(seg.inicio)} --> "
              f"{ditado.formatar_timestamp(seg.fim)}] "
              f"({seg.duracao:.2f}s, energia média {seg.energia_media:.3f}, "
              f"pico {seg.pico:.3f})")
    return 0


def cmd_transcrever(args: argparse.Namespace) -> int:
    resultado = ditado.transcrever(args.arquivo, backend_cmd=args.backend_cmd,
                                   limiar=args.limiar,
                                   pausa_minima=args.pausa_minima)
    conteudo = ditado.exportar(resultado, args.formato)
    _salvar_ou_imprimir(conteudo, args.saida)
    if resultado.get("aviso"):
        print(f"\nAviso: {resultado['aviso']}", file=sys.stderr)
    return 0


def cmd_formatar(args: argparse.Namespace) -> int:
    if args.texto:
        bruto = args.texto
    elif args.arquivo:
        with open(args.arquivo, encoding="utf-8") as f:
            bruto = f.read()
    else:
        print("Erro: informe um arquivo de texto ou use --texto.", file=sys.stderr)
        return 2
    _salvar_ou_imprimir(ditado.formatar_ditado(bruto) + "\n", args.saida)
    return 0


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ditado-por-voz-offline",
        description="Ditado e transcrição offline: analisa WAV, detecta trechos "
                    "de fala com timestamps e formata texto ditado. A "
                    "transcrição das palavras usa um backend externo "
                    "configurado por você (sem backend, os trechos são "
                    "marcados honestamente, sem inventar texto).",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("analisar", help="analisa um WAV e lista os trechos de fala")
    p.add_argument("arquivo", help="caminho do arquivo .wav")
    p.add_argument("--limiar", type=float, default=None,
                   help="energia mínima (0 a 1) para contar como fala; "
                        "padrão: automático")
    p.add_argument("--pausa-minima", type=float, default=0.4,
                   help="pausa em segundos que separa trechos (padrão: 0.4)")
    p.add_argument("--json", action="store_true", help="saída em JSON")
    p.set_defaults(func=cmd_analisar)

    p = sub.add_parser("transcrever", help="transcreve um WAV para txt, srt ou json")
    p.add_argument("arquivo", help="caminho do arquivo .wav")
    p.add_argument("--formato", choices=["txt", "srt", "json"], default="txt",
                   help="formato de saída (padrão: txt)")
    p.add_argument("--saida", help="arquivo de saída (padrão: mostra na tela)")
    p.add_argument("--backend-cmd", default=None,
                   help="comando externo de transcrição local; use {arquivo} "
                        "para o caminho do WAV e devolva o texto no stdout. "
                        "Também pode vir da variável DITADO_BACKEND_CMD")
    p.add_argument("--limiar", type=float, default=None,
                   help="energia mínima (0 a 1) para contar como fala")
    p.add_argument("--pausa-minima", type=float, default=0.4,
                   help="pausa em segundos que separa trechos (padrão: 0.4)")
    p.set_defaults(func=cmd_transcrever)

    p = sub.add_parser("formatar", help="pontua texto ditado cru")
    p.add_argument("arquivo", nargs="?", help="arquivo .txt com o texto ditado")
    p.add_argument("--texto", help="texto ditado direto na linha de comando")
    p.add_argument("--saida", help="arquivo de saída (padrão: mostra na tela)")
    p.set_defaults(func=cmd_formatar)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError, RuntimeError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
