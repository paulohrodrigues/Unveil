# Unveil

[English](README.md) · **Português (Brasil)**

Crie vídeos narrados de projetos de software no Codex ou Claude Code. Abra o projeto e experimente este pedido.

> Faça um vídeo de apresentação deste repositório em português, com cerca de 30 segundos. Mostre o problema que ele resolve e um exemplo do README.

O agente escreve o roteiro. O Unveil gera a narração em português brasileiro, anima as cenas e entrega um MP4 em Full HD com legendas SRT. Ao usar a URL de um repositório público, a última cena inclui um QR code para o GitHub.

## Instalação

Linux x86-64 com Git, curl, tar, sha256sum, Cairo e fontes de sistema. No Ubuntu, use os pacotes `libcairo2`, `fonts-lato` e `fonts-dejavu-core`. Execute como usuário comum.

```sh
curl -fsSL https://raw.githubusercontent.com/paulohrodrigues/Unveil/main/install.sh | sh
```

O instalador usa uv para preparar Python 3.12 e um ambiente isolado, baixa a voz Faber e registra a skill nos agentes detectados. Para escolher um agente, use `sh -s -- codex` ou `sh -s -- claude` no lugar de `sh` no final do comando. Para instalar a partir de uma cópia local, execute `sh install.sh both` na raiz do projeto.

Abra uma nova sessão. Você pode pedir o vídeo em linguagem natural ou chamar a skill diretamente.

| Agente | Exemplo |
| --- | --- |
| Codex | `$unveil Faça um vídeo de apresentação deste projeto.` |
| Claude Code | `/unveil Apresente https://github.com/pallets/click para desenvolvedores Python.` |

Se o comando não estiver no PATH, inclua `~/.local/bin` ou use `~/.local/bin/unveil`.

## Terminal

```sh
unveil doctor
unveil create https://github.com/pallets/click
unveil create .
unveil inspect .
```

Sem o agente, o comando `create` monta um rascunho por regras com a descrição e o README. Nesse modo, o modelo de tradução inglês → português é baixado no primeiro uso. A qualidade varia conforme a documentação. Use uma pasta local para projetos privados. O acesso direto por URL usa a API pública do GitHub e está sujeito aos limites dela.

Cada vídeo ganha uma pasta em `~/Videos/Unveil/` com vídeo, legendas, roteiro, áudio e prévias. Para escolher outro diretório, use `--output` ou `UNVEIL_OUTPUT`. Para reeditar, modifique as cenas de `story.json` e execute `unveil create . --script /caminho/story.json`. O formato das cenas está no [guia da skill](src/unveil/skills/unveil/SKILL.md). Use `speech` para o texto das legendas e `pronunciation` para ajustar a pronúncia da frase.

O CLI não executa o código do projeto. As cenas de código são ilustrações. O processamento de voz e imagem ocorre na máquina. Ao usar um agente, os trechos lidos ficam sujeitos às configurações de privacidade desse agente. Revise exemplos, informações privadas e direitos de uso antes de publicar. O Unveil não publica o vídeo.

## Integrações

```sh
unveil setup codex
unveil setup claude
unveil setup both
unveil remove both
```

A instalação usa `~/.agents/skills/unveil` e `~/.claude/skills/unveil` (ou `$CLAUDE_CONFIG_DIR/skills/unveil`). O comando `remove` retira as skills gerenciadas e preserva o CLI, os modelos e os vídeos. Repita a instalação para atualizar.

## Desenvolvimento

```sh
uv sync --locked
uv run python -m unittest discover -s tests
uv run unveil --help
```

O código do Unveil segue a [licença MIT](LICENSE). As dependências e os modelos têm termos próprios. Consulte [Piper](https://github.com/OHF-Voice/piper1-gpl), [Faber](https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/faber/medium), [Argos Translate](https://github.com/argosopentech/argos-translate) e [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) antes de redistribuir.
