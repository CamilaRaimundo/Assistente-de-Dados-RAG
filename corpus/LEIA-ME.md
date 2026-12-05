# Corpus de busca do assistente

Retrato da documentação do portfólio em 05/12/2026: os READMEs, guias de
estudo, documentos e ADRs dos onze projetos, da infraestrutura e da
observabilidade, na mesma estrutura de pastas em que foram escritos.

O portfólio começou num repositório só e depois foi dividido em um
repositório por projeto. A cópia aqui deixa a avaliação reproduzível: os
números do README do P10 saem deste conjunto, e não de uma documentação que
continua mudando em outros repositórios.

A documentação do próprio P10 está na cópia, mas fica fora da busca
(`EXCLUIDOS` em `src/assistente_dados/infrastructure/corpus.py`): ela cita as
perguntas da avaliação, e deixá-la no corpus seria vazamento do conjunto de
teste.

Este arquivo não entra no corpus: só os padrões de `PADROES` são lidos, e
`LEIA-ME.md` na raiz não está entre eles.
