---
name: sankhya-memoria
description: >
  Memória de trabalho do Sankhya (ERP) da empresa: ambiente, dicionário de dados, decisões, SQL
  validado, triggers e procedures, telas, relatórios .jrxml, incidentes, log diário e a Central de
  Ajuda Sankhya offline. Usar SEMPRE que a tarefa tocar o Sankhya: consultas no DBExplorer ou SQL
  Developer, tabelas TGF*/TSI*/TDD*/TMS*/AD_*, triggers/procedures, botões de ação (TSIBTA), telas e
  acessos (TDDPER), componentes de BI/HTML5, relatórios formatados, implantação teste→produção, ou
  dúvida de uso do ERP. Lê a memória antes de agir e grava o que aprendeu depois, para a base se
  realimentar sozinha.
---

# Sankhya Memória

> Regra de ouro: **ler antes de agir, registrar depois de agir.**

Tudo fica na pasta desta skill (chamada abaixo de `MEMORIA`). O script
`MEMORIA/scripts/memoria.py` roda de qualquer pasta. Se o caminho tiver espaço, use aspas.

Se `ambiente.md` ainda estiver com os campos `_(preencher)_`, a memória é nova. Pergunte ao usuário os
dados do ambiente (banco, URLs de teste/produção, versão) e preencha antes de seguir.

## 1. Antes de agir: ler

1. Leia **sempre** `MEMORIA/ambiente.md` (banco, schemas, URLs, limitações conhecidas).
2. Procure o assunto na memória antes de responder ou escrever SQL:
   ```bash
   python3 "MEMORIA/scripts/memoria.py" buscar TGFCAB CODTIPOPER
   ```
   Termos combinam com E na mesma linha. Comece pelo nome da tabela, da trigger ou da tela.
3. Abra o que for relevante:
   | Preciso de… | Onde |
   |---|---|
   | significado de tabela/campo | `dicionario-dados.md` |
   | IDACESSO → nome da tela | `mapa-telas.md` |
   | por que algo foi feito assim | `decisoes.md` |
   | como fazer algo repetível | `procedimentos/` |
   | SQL pronto e validado | `consultas/` (o cabeçalho diz se só lê ou altera) |
   | o que já foi tentado / estado atual | `log/AAAA-MM.md` (mais recente primeiro) e `levantamentos/` |
   | erro que já aconteceu | `incidentes/` |
   | dúvida de USO do ERP (tela, rotina, configuração) | wiki: `buscar termo --wiki`, ler o artigo e citar o `url_original` |
4. Em dúvida de uso do ERP, não invente passo a passo de tela. Se não houver artigo na wiki, diga isso.

## 2. Cuidados gerais no Sankhya

- No **DBExplorer**, SELECT vai **sem** `;` no fim (no Oracle dá ORA-00933). Bloco PL/SQL (trigger, procedure) termina com `;` depois do `END` e roda inteiro.
- Confirme sempre **em qual ambiente** (teste ou produção) algo vai rodar, e anote o ambiente ao registrar.
- Antes de compilar ou alterar algo na **produção**: guarde o fonte atual (backup em `levantamentos/`), deixe um script de rollback pronto e avise o usuário.
- Os objetos do teste e da produção podem estar em schemas diferentes do mesmo banco. Confira o schema em `ambiente.md` antes de prefixar nomes.
- Regras e padrões próprios da empresa ficam em `procedimentos/`. Siga o que estiver lá.

## 3. Depois de agir: registrar (obrigatório)

Ao terminar qualquer trabalho (consulta rodada, trigger escrita, descoberta, decisão, erro resolvido), grave o que se aprendeu **antes de encerrar a resposta**:

| O que aconteceu | Onde gravar |
|---|---|
| qualquer atividade | **uma linha no log**: `memoria.py log "texto" --ref caminho` |
| descobriu o que é uma tabela ou campo | linha em `dicionario-dados.md` (com "Validado em") |
| descobriu o nome de tela de um IDACESSO | `mapa-telas.md` |
| fato de infraestrutura (URL, versão, servidor, integração) | `ambiente.md` |
| decidiu entre alternativas | `decisoes.md`: `## AAAA-MM-DD — título` + decisão, motivo, descartado |
| SQL que vale reutilizar | `memoria.py novo consulta "titulo"` e preencher o cabeçalho |
| passo a passo repetível | `memoria.py novo procedimento "titulo"` |
| erro/problema resolvido | `memoria.py novo incidente "titulo"` |
| foto de dados numa data, ou fonte original antes de alterar | `memoria.py novo levantamento "titulo"` (ou `.sql` em `levantamentos/` com a data no nome) |
| nova versão de SQL/trigger | arquivo novo com a versão no nome (`-v2-`); não sobrescreva a versão que está em produção |

Como escrever:
- Data sempre absoluta (`AAAA-MM-DD`). Diga o **ambiente** (TESTE/PRODUÇÃO) em que algo foi visto ou rodado.
- Separe **CONFIRMADO** (visto no banco/tela) de **dedução / não confirmado**. Marque "não executado" no que ainda não rodou.
- Se um fato mudou, **corrija no lugar** (com a data) em vez de deixar duas versões contraditórias. O histórico fica no log.
- Linha do log: curta, no padrão `- AAAA-MM-DD — o que foi feito/descoberto → arquivo`.
- **Nunca** grave senha, token, chave de API ou dado pessoal (CPF, telefone, nome de cliente). Escreva "(no cofre)".

Depois de gravar:
```bash
python3 "MEMORIA/scripts/memoria.py" verificar      # links, índice, possíveis segredos
python3 "MEMORIA/scripts/memoria.py" salvar "resumo curto do que entrou"   # indexa + commit + push
```
`salvar` põe no `README.md` os arquivos novos com "(descrever)": troque por uma frase. Ele se recusa
a salvar se achar possível segredo ou dado pessoal. Em falso positivo (exemplo fictício), acrescente
`memoria:ignorar` na linha. Se o push falhar por falta de rede ou credencial, avise o usuário: o commit local fica guardado.

## 4. Wiki (Central de Ajuda Sankhya offline)

- A wiki não vem pronta: baixe-a uma vez (e de tempos em tempos, para pegar artigos novos). Precisa de `pip install requests markdownify`:
  ```bash
  cd "MEMORIA/wikipedia-erp" && python3 scraper.py --out ./wiki
  ```
- Os artigos ficam em `wikipedia-erp/wiki/<categoria>/<secao>/<titulo>-<id>.md`, com frontmatter `title`, `url_original` e `atualizado_em`. O índice é `wikipedia-erp/wiki/README.md`.
- Depois de atualizar: `memoria.py log "Wiki atualizada" --ref wikipedia-erp/` e `salvar`.
