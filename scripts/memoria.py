#!/usr/bin/env python3
"""Ferramenta da skill sankhya-memoria: buscar, registrar, indexar e salvar a memória.

Uso (de qualquer pasta):
    python3 memoria.py buscar "TGFCAB" [--wiki]
    python3 memoria.py log "texto da atividade" [--ref caminho] [--data AAAA-MM-DD]
    python3 memoria.py novo incidente|procedimento|levantamento|consulta "título curto"
    python3 memoria.py indexar [--dry-run]
    python3 memoria.py verificar
    python3 memoria.py salvar "mensagem do commit"
"""
import argparse
import datetime as dt
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote

RAIZ = Path(__file__).resolve().parent.parent
README = RAIZ / "README.md"
WIKI = RAIZ / "wikipedia-erp" / "wiki"
MARCA_INDICE = "## Índice de arquivos"

# Pastas cujos arquivos são indexados um a um; nas demais o índice aponta para a pasta.
CATEGORIAS = {"consultas", "procedimentos", "incidentes", "levantamentos"}
IGNORAR_DIRS = {".git", "scripts", "_export-github", "wikipedia-erp", "__pycache__", "log"}
IGNORAR_RAIZ = {"README.md", "SKILL.md", ".gitignore"}
TEXTO_EXT = {".md", ".sql", ".jsp", ".html", ".js", ".css", ".py", ".txt", ".xml", ".jrxml", ".json"}

SEGREDOS = [
    re.compile(r"(senha|password|passwd|pwd|secret|token|api[_-]?key)\s*[:=]\s*['\"]?[A-Za-z0-9_\-\.@#$%!]{6,}", re.I),
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),  # chave Google
    re.compile(r"eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),  # JWT
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),  # token GitHub
    re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),  # CPF formatado
    re.compile(r"\(?\b\d{2}\)?\s?9\d{4}-?\d{4}\b"),  # celular com DDD
]
# Linha com esta marca não é acusada (use só em falso positivo, ex.: exemplo fictício).
IGNORAR_MARCA = "memoria:ignorar"

MODELOS = {
    "incidente": ("incidentes", "{data}-{slug}.md", "incidentes/_modelo.md"),
    "procedimento": ("procedimentos", "{slug}.md", "procedimentos/_modelo.md"),
    "levantamento": ("levantamentos", "{data}-{slug}.md", "levantamentos/_modelo.md"),
    "consulta": ("consultas", "{slug}.sql", "consultas/_modelo.sql"),
}


def hoje() -> str:
    return dt.date.today().isoformat()


def slugify(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:70] or "sem-titulo"


def rel(p: Path) -> str:
    return p.relative_to(RAIZ).as_posix()


def link(caminho: str) -> str:
    return quote(caminho, safe="/-_.~")


def arquivos_memoria():
    """Arquivos da memória (sem wiki, scripts, .git e modelos)."""
    for p in sorted(RAIZ.rglob("*")):
        if not p.is_file():
            continue
        partes = p.relative_to(RAIZ).parts
        if partes[0] in IGNORAR_DIRS or p.name.startswith("_modelo"):
            continue
        if len(partes) == 1 and p.name in IGNORAR_RAIZ:
            continue
        yield p


def eh_texto(p: Path) -> bool:
    return p.suffix.lower() in TEXTO_EXT


# ---------------------------------------------------------------- buscar
def cmd_buscar(a):
    termos = [t.lower() for t in a.termo]
    if a.wiki:
        achados = []
        for p in WIKI.rglob("*.md"):
            if p.name == "README.md":
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore").lower()
            if all(t in txt for t in termos):
                achados.append((sum(txt.count(t) for t in termos), p))
        achados.sort(key=lambda x: -x[0])
        for n, p in achados[: a.limite]:
            titulo = next((l[7:].strip() for l in p.open(encoding="utf-8", errors="ignore") if l.startswith("title:")), "")
            print(f"{n:4d}  {rel(p)}  {titulo}")
        print(f"\n{len(achados)} artigo(s) da wiki com: {' + '.join(a.termo)}")
        return 0
    total = 0
    for p in list(arquivos_memoria()) + sorted((RAIZ / "log").glob("*.md")):
        if not eh_texto(p):
            continue
        linhas = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        hits = [(i, l) for i, l in enumerate(linhas, 1) if all(t in l.lower() for t in termos)]
        if not hits:
            continue
        for i, l in hits[:3]:
            print(f"{rel(p)}:{i}: {l.strip()[:220]}")
        if len(hits) > 3:
            print(f"{rel(p)}: ... +{len(hits) - 3} linha(s)")
        total += 1
        if total >= a.limite:
            print("(limite atingido; refine a busca)")
            break
    if not total:
        print("Nada na memória. Para dúvida de USO do ERP tente --wiki.")
    return 0


# ---------------------------------------------------------------- log
def cmd_log(a):
    data = a.data or hoje()
    dt.date.fromisoformat(data)
    arq = RAIZ / "log" / f"{data[:7]}.md"
    arq.parent.mkdir(exist_ok=True)
    if not arq.exists():
        arq.write_text(f"# Log — {data[:7]}\n\n", encoding="utf-8")
    texto = " ".join(a.texto.split())
    linha = f"- {data} — {texto}" + (f" → {', '.join(a.ref)}" if a.ref else "")
    conteudo = arq.read_text(encoding="utf-8")
    if not conteudo.endswith("\n"):
        conteudo += "\n"
    arq.write_text(conteudo + linha + "\n", encoding="utf-8")
    print(f"{rel(arq)}: {linha}")
    return 0


# ---------------------------------------------------------------- novo
def cmd_novo(a):
    pasta, padrao, modelo = MODELOS[a.tipo]
    data = hoje()
    destino = RAIZ / pasta / padrao.format(data=data, slug=slugify(a.titulo))
    if destino.exists():
        print(f"Já existe: {rel(destino)}")
        return 1
    base = (RAIZ / modelo).read_text(encoding="utf-8")
    base = base.replace("AAAA-MM-DD", data).replace("título curto", a.titulo).replace("Título", a.titulo)
    destino.write_text(base, encoding="utf-8")
    print(rel(destino))
    indexar(dry=False, silencioso=True)
    return 0


# ---------------------------------------------------------------- indexar
def alvo_indice(p: Path) -> str:
    partes = p.relative_to(RAIZ).parts
    if len(partes) == 1:
        return partes[0]
    if partes[0] in CATEGORIAS and len(partes) == 2:
        return "/".join(partes)
    return "/".join(partes[:2] if len(partes) >= 3 else partes[:1]) + "/"


def coberto(caminho: str, readme: str) -> bool:
    candidatos = [caminho]
    partes = caminho.rstrip("/").split("/")
    candidatos += ["/".join(partes[:i]) + "/" for i in range(1, len(partes))]
    return any(f"]({c})" in readme or f"]({link(c)})" in readme for c in candidatos)


def indexar(dry: bool, silencioso: bool = False):
    readme = README.read_text(encoding="utf-8")
    faltam = []
    for p in arquivos_memoria():
        alvo = alvo_indice(p)
        if alvo not in faltam and not coberto(alvo, readme):
            faltam.append(alvo)
    if not faltam:
        if not silencioso:
            print("Índice em dia.")
        return []
    if dry:
        if silencioso:
            return faltam
        print("Fora do índice do README:")
        for f in faltam:
            print(f"  {f}")
        return faltam
    if MARCA_INDICE not in readme:
        readme = readme.rstrip("\n") + f"\n\n{MARCA_INDICE}\n"
    novas = "".join(f"- [{f}]({link(f)}) — (descrever)\n" for f in faltam)
    readme = readme.rstrip("\n") + "\n" + novas
    README.write_text(readme, encoding="utf-8")
    for f in faltam:
        print(f"indexado: {f}  ← trocar '(descrever)' por uma frase no README")
    return faltam


def cmd_indexar(a):
    indexar(dry=a.dry_run)
    return 0


# ---------------------------------------------------------------- verificar
def links_quebrados():
    readme = README.read_text(encoding="utf-8")
    quebrados = []
    for alvo in re.findall(r"\]\(([^)#\s]+)\)", readme):
        if alvo.startswith(("http://", "https://", "mailto:")):
            continue
        from urllib.parse import unquote
        if not (RAIZ / unquote(alvo)).exists():
            quebrados.append(alvo)
    return quebrados


def segredos():
    achados = []
    for p in list(arquivos_memoria()) + sorted((RAIZ / "log").glob("*.md")):
        if not eh_texto(p):
            continue
        for i, l in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if IGNORAR_MARCA not in l and any(r.search(l) for r in SEGREDOS):
                achados.append(f"{rel(p)}:{i}: {l.strip()[:160]}")
    return achados


def consultas_sem_cabecalho():
    sem = []
    for p in sorted((RAIZ / "consultas").rglob("*.sql")):
        if p.name.startswith("_modelo"):
            continue
        cab = p.read_text(encoding="utf-8", errors="ignore")[:1500]
        if "Objetivo" not in cab:
            sem.append(rel(p))
    return sem


def cmd_verificar(a):
    ok = True
    q = links_quebrados()
    if q:
        ok = False
        print("Links quebrados no README:")
        for x in q:
            print(f"  {x}")
    f = indexar(dry=True, silencioso=True)
    if f:
        print("Fora do índice (rode: memoria.py indexar):")
        for x in f:
            print(f"  {x}")
    s = segredos()
    if s:
        ok = False
        print("POSSÍVEL SEGREDO/DADO PESSOAL — remover antes de salvar:")
        for x in s:
            print(f"  {x}")
    c = consultas_sem_cabecalho()
    if c:
        print(f"Info: {len(c)} SQL sem cabeçalho '-- Objetivo' (modelo: consultas/_modelo.sql)" + ("" if a.detalhes else " — ver com --detalhes"))
        if a.detalhes:
            for x in c:
                print(f"  {x}")
    mes = RAIZ / "log" / f"{hoje()[:7]}.md"
    if not mes.exists():
        print(f"Aviso: ainda não há {rel(mes)} (normal se nada foi feito neste mês).")
    if ok and not f:
        print("Memória OK.")
    return 0 if ok else 1


# ---------------------------------------------------------------- salvar
def git(*args, check=True):
    return subprocess.run(["git", "-C", str(RAIZ), *args], check=check, text=True, capture_output=True)


def cmd_salvar(a):
    if segredos():
        print("Abortado: há possível segredo/dado pessoal. Rode 'memoria.py verificar'.")
        return 1
    indexar(dry=False, silencioso=True)
    git("add", "-A", "--", ".")
    if not git("diff", "--cached", "--quiet", "--", ".", check=False).returncode:
        print("Nada novo para salvar.")
        return 0
    git("commit", "-m", f"memoria: {a.mensagem}")
    print(git("log", "-1", "--oneline").stdout.strip())
    if a.sem_push:
        return 0
    r = git("pull", "--rebase", "--autostash", check=False)
    if r.returncode:
        print("pull --rebase falhou; resolva o conflito e rode 'git push':\n" + r.stderr)
        return 1
    r = git("push", check=False)
    print(r.stderr.strip() or r.stdout.strip())
    return r.returncode


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("buscar", help="procura termo(s) na memória (ou na wiki com --wiki)")
    b.add_argument("termo", nargs="+")
    b.add_argument("--wiki", action="store_true")
    b.add_argument("--limite", type=int, default=40)
    b.set_defaults(f=cmd_buscar)

    l = sub.add_parser("log", help="acrescenta uma linha no log do mês")
    l.add_argument("texto")
    l.add_argument("--ref", action="append", help="arquivo relacionado (pode repetir)")
    l.add_argument("--data", help="AAAA-MM-DD (padrão: hoje)")
    l.set_defaults(f=cmd_log)

    n = sub.add_parser("novo", help="cria arquivo a partir do modelo e indexa")
    n.add_argument("tipo", choices=sorted(MODELOS))
    n.add_argument("titulo")
    n.set_defaults(f=cmd_novo)

    i = sub.add_parser("indexar", help="põe no README os arquivos que faltam")
    i.add_argument("--dry-run", action="store_true")
    i.set_defaults(f=cmd_indexar)

    v = sub.add_parser("verificar", help="links, índice, segredos, cabeçalhos")
    v.add_argument("--detalhes", action="store_true")
    v.set_defaults(f=cmd_verificar)

    s = sub.add_parser("salvar", help="indexa, faz commit e push")
    s.add_argument("mensagem")
    s.add_argument("--sem-push", action="store_true")
    s.set_defaults(f=cmd_salvar)

    a = ap.parse_args()
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
