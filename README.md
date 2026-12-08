# Sankhya Memória: skill do Claude Code

Uma memória de trabalho para quem desenvolve ou dá suporte no **Sankhya (ERP)** com o Claude Code.
A skill faz o Claude **ler a memória antes de agir** (ambiente, dicionário de dados, decisões, SQL
já validado, incidentes) e **registrar o que aprendeu depois**. Assim, a cada tarefa a base fica mais completa.

Inclui um script para baixar a **Central de Ajuda Sankhya** em Markdown, para o Claude responder
dúvidas de uso do ERP com base nos artigos oficiais, e não de memória.

## Como usar

> ⚠️ Sua memória vai guardar dados internos da empresa (servidores, URLs, usuários, regras de negócio).
> **Guarde-a sempre num repositório PRIVADO.** Este repositório público é só o modelo vazio.

1. Crie a sua cópia privada: no GitHub, **Use this template → Private**. Outra opção é clonar este
   repositório e trocar o `origin` por um repositório privado seu.
2. Clone a sua cópia e instale como skill:
   ```bash
   git clone https://github.com/<voce>/<sua-memoria-privada>.git ~/sankhya-memoria
   ln -s ~/sankhya-memoria ~/.claude/skills/sankhya-memoria
   ```
3. (Opcional) Baixe a Central de Ajuda (precisa de `pip install requests markdownify`):
   ```bash
   cd ~/sankhya-memoria/wikipedia-erp && python3 scraper.py --out ./wiki
   ```
4. Abra o Claude Code e peça algo do Sankhya. Na primeira vez, ele vai perguntar os dados do
   ambiente para preencher o `ambiente.md`.

Requisitos: Python 3.9+ e git. O script `memoria.py` não depende de nenhuma biblioteca externa.

## O script `scripts/memoria.py`

| Comando | O que faz |
|---|---|
| `buscar TERMO [TERMO…] [--wiki]` | procura na memória (ou nos artigos da wiki) |
| `log "texto" [--ref arquivo]` | acrescenta uma linha datada em `log/AAAA-MM.md` |
| `novo consulta\|procedimento\|incidente\|levantamento "título"` | cria o arquivo a partir do modelo e o põe no índice |
| `indexar [--dry-run]` | põe no índice abaixo os arquivos que ainda não estão nele |
| `verificar [--detalhes]` | links quebrados, arquivos fora do índice, possíveis senhas, tokens, CPF ou celular |
| `salvar "mensagem"` | verifica, indexa, faz commit e push (recusa se achar possível segredo) |

## Estrutura

| Caminho | O que guarda |
|---|---|
| `SKILL.md` | Instruções da skill para o Claude |
| `README.md` | Este arquivo + índice de todos os arquivos da memória |
| `ambiente.md` | Servidores, versões, banco, URLs, integrações (sem senhas) |
| `dicionario-dados.md` | Tabelas, campos e significados descobertos |
| `mapa-telas.md` | IDACESSO → nome da tela no menu |
| `decisoes.md` | Decisões tomadas e o porquê |
| `consultas/` | SQL útil e validado, um `.sql` por consulta, com cabeçalho |
| `procedimentos/` | Passo a passo de tarefas repetíveis (runbooks) |
| `incidentes/` | Um arquivo por problema: sintoma, causa, solução |
| `levantamentos/` | Fotografias de dados numa data, fonte original antes de alterar |
| `log/` | Diário: `AAAA-MM.md`, uma linha por atividade |
| `wikipedia-erp/` | `scraper.py` e, depois de rodar, `wiki/` com a Central de Ajuda offline |

## Convenções
- Datas em `AAAA-MM-DD`. Nomes de arquivo em minúsculas, com hífen.
- **Nunca** gravar senhas, tokens ou dados pessoais de clientes ou colaboradores.
- Toda consulta SQL indica: objetivo, tabelas, se só lê ou altera dados, e a data de validação.
- Separar o que foi **confirmado** do que é **dedução**, e dizer em qual **ambiente** (teste/produção).

## Aviso
Projeto independente, sem vínculo com a Sankhya. A Central de Ajuda é conteúdo da Sankhya: o
`scraper.py` baixa os artigos públicos para uso pessoal offline. Não republique esse conteúdo.

## Licença
[MIT](LICENSE). Vale para o código e os modelos deste repositório, não para os artigos que o
`scraper.py` baixa (esses continuam sendo da Sankhya).

## Índice de arquivos
<!-- Mantido pelo scripts/memoria.py (indexar/salvar). Troque "(descrever)" por uma frase. -->
- [ambiente.md](ambiente.md)
- [dicionario-dados.md](dicionario-dados.md)
- [mapa-telas.md](mapa-telas.md)
- [decisoes.md](decisoes.md)
