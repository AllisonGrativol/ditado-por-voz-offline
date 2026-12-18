# Ditado por Voz Offline

![Ditado por Voz Offline](assets/banner.svg)

<p align="center"><img src="assets/logo.svg" alt="Logotipo Ditado por Voz Offline" width="120"></p>

Aplicação de ditado e transcrição de voz offline, com foco em privacidade e produtividade.

> **Status:** MVP funcional testado em 2026-12-17. O núcleo (análise de WAV,
> detecção de trechos de fala com timestamps, exportação txt/srt/json e
> formatação de texto ditado) funciona só com a biblioteca padrão do Python.
> O reconhecimento das palavras depende de um backend externo que você
> configura — veja os limites honestos abaixo.

## O que funciona hoje

- **Analisar WAV**: duração, canais, taxa de amostragem, bits por amostra e
  detecção dos trechos com som, separados pelas pausas (energia RMS por
  janelas de 50 ms, limiar automático ou manual).
- **Transcrever com timestamps**: exporta `.txt`, `.srt` (legenda) ou `.json`
  com início/fim de cada trecho de fala.
- **Backend plugável**: com `--backend-cmd` (ou a variável
  `DITADO_BACKEND_CMD`), um comando externo local da sua escolha recebe o WAV
  e devolve o texto, que é formatado e exportado.
- **Formatar texto ditado**: comandos falados como "ponto", "vírgula",
  "ponto de interrogação" e "nova linha" viram pontuação de verdade, com
  capitalização automática.

## Instalação

Não precisa instalar nada além do Python 3.11+ (sem `pip`, sem dependências):

```bash
git clone https://github.com/AllisonGrativol/ditado-por-voz-offline.git
cd ditado-por-voz-offline
python3 src/main.py --help
```

## Uso (exemplos reais, executados em 2026-12-17)

Analisar um áudio:

```bash
$ python3 src/main.py analisar voz.wav
Arquivo: voz.wav
Duração: 3.77s | Canais: 1 | Taxa: 16000 Hz | Bits/amostra: 16
Trechos de fala detectados: 1
  1. [00:00:00.250 --> 00:00:03.450] (3.20s, energia média 0.172, pico 0.549)
```

Transcrever para legenda `.srt` (sem backend, os trechos são marcados
honestamente em vez de inventar palavras):

```bash
$ python3 src/main.py transcrever voz.wav --formato srt --saida voz.srt
$ cat voz.srt
1
00:00:00,250 --> 00:00:03,450
[trecho de fala detectado — configure um backend de transcrição]
```

Com um backend local configurado por você (o comando recebe `{arquivo}` e
devolve o texto no stdout):

```bash
python3 src/main.py transcrever voz.wav --formato txt \
  --backend-cmd "meu-motor-local {arquivo}"
# ou: export DITADO_BACKEND_CMD="meu-motor-local {arquivo}"
```

Formatar texto ditado:

```bash
$ python3 src/main.py formatar --texto "bom dia vírgula tudo bem ponto de interrogação nova linha estou estudando python ponto"
Bom dia, tudo bem?
Estou estudando python.
```

## Limites honestos

- **Este MVP não embute um modelo de reconhecimento de fala.** Sem backend,
  ele detecta *onde* há fala e marca os trechos com timestamps, mas **não**
  reconhece as palavras. Para transcrever de verdade, configure um motor de
  fala local gratuito da sua escolha via `--backend-cmd`.
- Só lê arquivos **WAV** (PCM 8/16/24/32 bits). Outros formatos precisam ser
  convertidos antes (ex.: com ffmpeg).
- A detecção de trechos é por energia do som: ruído alto pode virar "fala" e
  fala muito baixa pode passar despercebida. Ajuste com `--limiar` e
  `--pausa-minima`.
- Nada é enviado para a internet: tudo roda na sua máquina.

## Testes

```bash
python3 -m unittest discover -s tests -v
# 12 testes, todos passando (WAV sintético gerado nos próprios testes, sem rede)
```

## Estrutura

```text
.
├── assets/banner.svg
├── docs/architecture.md
├── src/
│   ├── main.py    # CLI (analisar / transcrever / formatar)
│   └── ditado.py  # núcleo: análise de WAV, backend, formatação, exportação
├── tests/test_ditado.py
├── .gitignore
├── LICENSE
├── PROMPT-MUSE.md
└── README.md
```

## Roadmap

- [x] Definir o menor caso de uso funcional
- [x] Implementar o núcleo com testes
- [x] Adicionar exemplo reproduzível de uso
- [x] Revisar segurança, privacidade e limites
- [ ] Gravação direto do microfone e atalho global de ditado
- [ ] Guia passo a passo para plugar um motor de fala local gratuito

## PROMPT PARA COLOCAR NO MUSE

Copie o texto abaixo e cole no Muse para ele instalar, implementar, testar e deixar esta ferramenta funcionando no seu computador:

```text
Muse, instale e deixe funcionando neste computador a ferramenta Ditado por Voz Offline.

Repositório: https://github.com/AllisonGrativol/ditado-por-voz-offline
O que ela é: Aplicação de ditado e transcrição de voz offline, com foco em privacidade e produtividade.
Topics do projeto: python, speech-to-text, offline, productivity, ai, educacao

Faça tudo, nesta ordem, sem pular etapa:

1. ANALISE O REPOSITÓRIO INTEIRO antes de programar: README.md, docs/architecture.md, descrição, topics e estrutura de pastas. Entenda qual é a ferramenta, para quem ela serve e qual é o menor funcionamento real e útil dela. Se algo estiver ambíguo, escolha a opção mais simples e segura e me diga o que escolheu.

2. IMPLEMENTE O CÓDIGO COMPLETO E FUNCIONAL dentro de src/, certinho e organizado: ponto de entrada claro (ex.: src/main.py ou CLI equivalente), código limpo e comentado em português onde ajudar, mensagens de erro claras, sem senha/token/dado pessoal no código, e requirements.txt ou pyproject.toml quando houver dependências (prefira biblioteca padrão e ferramentas gratuitas). Nada de código de mentira, função vazia ou "TODO" no caminho principal.

3. CRIE TESTES em tests/ cobrindo o caminho principal e os erros mais comuns, e RODE os testes até todos passarem. Se um teste falhar, corrija o código, não o teste só para passar.

4. INSTALE A FERRAMENTA NESTE COMPUTADOR: baixe/clone o repositório, instale as dependências, configure o que for preciso e deixe um comando ou atalho pronto para eu usar. Peça minha confirmação antes de instalar algo fora da pasta do projeto ou que peça permissão de administrador, e não apague meus arquivos.

5. DOCUMENTE INSTALAÇÃO E USO passo a passo no README, em português brasileiro simples, com exemplos reais de comando (entrada e saída esperada), para qualquer pessoa saber utilizar a ferramenta certinho sem precisar adivinhar nada. Atualize o README somente com o que foi realmente implementado e testado — nunca apresente como pronto algo que não funciona.

6. ORGANIZE AS IMAGENS: mantenha o banner em assets/banner.svg referenciado no topo do README e, quando fizer sentido, adicione diagrama ou imagem de exemplo em assets/ explicando o fluxo da ferramenta. Deixe a estrutura profissional: README, PROMPT-MUSE.md, docs/architecture.md, LICENSE, .gitignore, src/, tests/ e assets/.

RESPONSABILIDADE: respeite direitos autorais, privacidade, consentimento das pessoas e os termos de uso dos serviços envolvidos. Não implemente nada para burlar proteções, coletar dados de terceiros sem consentimento ou usar a ferramenta de forma abusiva.

7. VERIFIQUE EXECUTANDO DE VERDADE: rode a ferramenta com um exemplo real, mostre a saída, rode os testes de novo e só considere pronto quando funcionar. No final, me entregue um resumo curto: o que a ferramenta faz, onde ficou instalada, o comando para usar, o que foi testado e passou, e como desinstalar se eu quiser.

Meta: sair de repositório só organizado para ferramenta nota 10 — funcionando, testada, documentada e bonita.

AUTONOMIA TOTAL (prompt único): este é um super prompt de ponta a ponta — eu mando uma vez só e você faz tudo lá dentro, sem eu precisar mandar vários comandos depois. Não pare no meio, não faça perguntas desnecessárias e decida sozinho todos os detalhes razoáveis (estrutura, nomes de arquivos, biblioteca gratuita, formato de saída). Só pare e me pergunte se houver bloqueio real de permissão/segurança ou uma decisão que só eu posso tomar. Se uma etapa falhar, tente outra forma segura antes de desistir, e continue até a ferramenta estar funcionando e testada.
```

## Licença

MIT. Consulte `LICENSE`.
