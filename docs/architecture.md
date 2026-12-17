# Arquitetura — Ditado por Voz Offline

## Visão geral

Aplicação de ditado e transcrição de voz offline, com foco em privacidade e produtividade.

## Componentes planejados

- Entrada e validação: captura de áudio, transcrição local, atalhos e exportação de texto.
- Núcleo: regras isoladas da interface, para facilitar testes.
- Saída: resultados legíveis para pessoas e, quando fizer sentido, formato estruturado para automação.
- Observabilidade: logs sem segredos e mensagens acionáveis.

## Princípios

- Começar pelo menor fluxo completo.
- Não coletar nem enviar dados sem necessidade explícita.
- Falhar de forma segura e explicar o limite encontrado.
- Manter exemplos reproduzíveis e testes junto do código.
