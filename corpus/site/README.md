# Site do portfólio

Página única com os onze projetos e o plano de carreira. É gerada em Python a
partir do que cada projeto mediu: nenhum número é digitado no HTML.

## Como funciona

```mermaid
flowchart LR
    R[resultados.json de cada projeto<br/>tabela do P2, medição do P3] --> G[gerador/dados.py<br/>lê e confere]
    G --> S[gerador/graficos.py<br/>SVG na quadrícula]
    T[src/styles/tokens.css<br/>+ site.css] --> P[publico/estilo.css]
    G & S --> H[publico/index.html]
```

- **Sem script.** A CSP é `script-src 'none'` e não há estilo inline.
- **Tokens.** Cor só em `src/styles/tokens.css`, com contraste conferido por
  `scripts/verificar-contraste.mjs`. A identidade está em [DESIGN.md](DESIGN.md).
- **Sincronia.** O teste `test_publico_versionado_esta_atualizado` falha se
  algum projeto mudar de número e o site não for gerado de novo.

## Como gerar

```bash
cd site
uv run python -m gerador                    # grava publico/index.html e publico/estilo.css
node scripts/verificar-contraste.mjs        # 62 pares de cor, dois temas
```

Para ver: abrir `publico/index.html` no navegador.

## Como testar

```bash
uv run pytest site
node --test site/tests/verificar-contraste.node-test.mjs site/tests/exportar-tokens.node-test.mjs
```

## Publicação

`vercel.json` serve a pasta `publico/` sem passo de construção e manda os
cabeçalhos de segurança (CSP, HSTS, `nosniff`, `Referrer-Policy`,
`Permissions-Policy`). A publicação depende da conta da autora.
