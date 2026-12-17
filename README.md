# Ditado por Voz Offline

![Ditado por Voz Offline](assets/banner.svg)

Aplicação de ditado e transcrição de voz offline, com foco em privacidade e produtividade.

> **Status:** estrutura inicial e desenho do projeto em desenvolvimento. Este repositório ainda não deve ser tratado como ferramenta pronta para produção.

## Objetivo

Construir uma solução pequena, testável e documentada, evoluindo por entregas verificáveis em vez de promessas genéricas.

## Escopo planejado

- Captura de áudio, transcrição local, atalhos e exportação de texto.
- Interface simples, mensagens de erro claras e configuração por arquivo de exemplo.
- Testes automatizados para o comportamento principal.
- Documentação de instalação, uso, limites e decisões técnicas.

## Stack planejada

- Python 3.11+
- Git e GitHub para versionamento e revisão

## Estrutura

```text
.
├── docs/
│   └── architecture.md
├── src/
├── tests/
├── .gitignore
├── LICENSE
└── README.md
```

## Instalação e uso

A instalação executável será publicada junto do primeiro MVP. Até lá, use `docs/architecture.md` como referência do desenho e acompanhe o roadmap abaixo.

```bash
git clone https://github.com/AllisonGrativol/ditado-por-voz-offline.git
cd ditado-por-voz-offline
```

## Roadmap

- [ ] Definir o menor caso de uso funcional
- [ ] Implementar o núcleo com testes
- [ ] Adicionar exemplo reproduzível de uso
- [ ] Revisar segurança, privacidade e limites
- [ ] Publicar a primeira versão utilizável

## PROMPT PARA COLOCAR NO MUSE

Copie o texto abaixo e cole no Muse para ele instalar esta ferramenta no seu computador:

```text
Muse, instale a ferramenta Ditado por Voz Offline neste computador agora.

Repositório: https://github.com/AllisonGrativol/ditado-por-voz-offline
Para que ela serve: Aplicação de ditado e transcrição de voz offline, com foco em privacidade e produtividade.

Faça a instalação completa neste computador: baixe/clone o repositório, leia o README.md e o docs/architecture.md, instale as dependências gratuitas necessárias, configure a ferramenta, rode os testes e um exemplo de uso, e deixe um comando ou atalho pronto para eu usar. Se alguma parte ainda estiver só na estrutura inicial, implemente o menor funcionamento real necessário para instalar e usar a ferramenta, sem fingir que algo está pronto sem testar.

Regras: explique em português brasileiro simples o que você instalou e como eu uso; não apague meus arquivos; peça minha confirmação antes de instalar algo fora da pasta do projeto ou que peça permissão de administrador; não coloque senhas ou tokens no código. Respeite direitos autorais, privacidade, termos de uso e consentimento das pessoas.

No final, me mostre: onde a ferramenta ficou instalada, o comando para abrir/usar, o resultado do teste e como desinstalar se eu quiser.
```

## Licença

MIT. Consulte `LICENSE`.
