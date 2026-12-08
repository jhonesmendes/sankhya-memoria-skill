#!/usr/bin/env python3
"""
Sankhya Help Center -> Markdown scraper
=========================================

Baixa TODOS os artigos publicos de https://ajuda.sankhya.com.br/
(um Zendesk Help Center) usando a API oficial em JSON, e gera um
arquivo .md por artigo, organizado em pastas:

    output/<categoria>/<secao>/<artigo>.md

Requisitos:
    pip install requests markdownify

Uso:
    python scraper.py
    python scraper.py --out ./meu_wiki --locale pt-br
    python scraper.py --delay 0.5   # mais lento e "gentil" com o servidor
"""

import argparse
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

import requests
from markdownify import markdownify as html_to_md

BASE_URL = "https://ajuda.sankhya.com.br"
API = f"{BASE_URL}/api/v2/help_center"


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------

def slugify(text: str, max_len: int = 80) -> str:
    """Converte um titulo em um nome de arquivo/pasta seguro."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return (text or "sem-titulo")[:max_len]


def get_json(session: requests.Session, url: str, params: dict | None = None, retries: int = 5):
    """GET com retry/backoff simples para lidar com rate limiting (HTTP 429)."""
    for attempt in range(1, retries + 1):
        resp = session.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 429:
            wait = int(resp.headers.get("Retry-After", 5))
            print(f"  [rate limit] aguardando {wait}s...")
            time.sleep(wait)
            continue
        if resp.status_code >= 500:
            wait = 2 ** attempt
            print(f"  [erro {resp.status_code}] tentativa {attempt}/{retries}, aguardando {wait}s...")
            time.sleep(wait)
            continue
        resp.raise_for_status()
    raise RuntimeError(f"Falha ao buscar {url} apos {retries} tentativas")


def paginate(session: requests.Session, first_url: str, params: dict, item_key: str):
    """Percorre todas as paginas de um endpoint da API do Zendesk Help Center."""
    url = first_url
    p = dict(params)
    while url:
        data = get_json(session, url, p)
        for item in data.get(item_key, []):
            yield item
        url = data.get("next_page")
        p = None  # next_page ja vem com querystring completa


# --------------------------------------------------------------------------
# Coleta de categorias / secoes / artigos
# --------------------------------------------------------------------------

def fetch_categories(session, locale):
    url = f"{API}/{locale}/categories.json"
    return {c["id"]: c for c in paginate(session, url, {"per_page": 100}, "categories")}


def fetch_sections(session, locale):
    url = f"{API}/{locale}/sections.json"
    return {s["id"]: s for s in paginate(session, url, {"per_page": 100}, "sections")}


def fetch_articles(session, locale):
    url = f"{API}/{locale}/articles.json"
    params = {"per_page": 100, "sort_by": "title", "sort_order": "asc"}
    yield from paginate(session, url, params, "articles")


# --------------------------------------------------------------------------
# Conversao para Markdown
# --------------------------------------------------------------------------

def article_to_markdown(article: dict, category_name: str, section_name: str) -> str:
    body_html = article.get("body") or ""
    body_md = html_to_md(body_html, heading_style="ATX", bullets="-")
    body_md = re.sub(r"\n{3,}", "\n\n", body_md).strip()

    frontmatter = (
        "---\n"
        f"title: \"{article.get('title', '').replace(chr(34), chr(39))}\"\n"
        f"id: {article.get('id')}\n"
        f"categoria: \"{category_name}\"\n"
        f"secao: \"{section_name}\"\n"
        f"url_original: {article.get('html_url')}\n"
        f"atualizado_em: {article.get('updated_at')}\n"
        "---\n\n"
    )
    return frontmatter + f"# {article.get('title', '')}\n\n" + body_md + "\n"


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Baixa o Help Center Sankhya inteiro em Markdown")
    parser.add_argument("--out", default="./output", help="Pasta de saida (default: ./output)")
    parser.add_argument("--locale", default="pt-br", help="Locale do help center (default: pt-br)")
    parser.add_argument("--delay", type=float, default=0.2, help="Segundos de espera entre artigos (default: 0.2)")
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update({"User-Agent": "sankhya-wiki-scraper/1.0"})

    print("Buscando categorias...")
    categories = fetch_categories(session, args.locale)
    print(f"  {len(categories)} categorias encontradas")

    print("Buscando secoes...")
    sections = fetch_sections(session, args.locale)
    print(f"  {len(sections)} secoes encontradas")

    print("Baixando artigos (isso pode levar alguns minutos)...")
    index_lines = ["# Indice - Central de Ajuda Sankhya\n"]
    count = 0
    errors = []

    for article in fetch_articles(session, args.locale):
        try:
            section = sections.get(article.get("section_id"), {})
            category = categories.get(section.get("category_id"), {})

            category_name = category.get("name", "sem-categoria")
            section_name = section.get("name", "sem-secao")

            folder = out_dir / slugify(category_name) / slugify(section_name)
            folder.mkdir(parents=True, exist_ok=True)

            filename = f"{slugify(article['title'])}-{article['id']}.md"
            filepath = folder / filename

            md = article_to_markdown(article, category_name, section_name)
            filepath.write_text(md, encoding="utf-8")

            rel_path = filepath.relative_to(out_dir)
            index_lines.append(f"- [{article['title']}]({rel_path.as_posix()})")

            count += 1
            if count % 25 == 0:
                print(f"  {count} artigos salvos...")

            time.sleep(args.delay)

        except Exception as e:
            errors.append((article.get("id"), article.get("title"), str(e)))
            print(f"  [ERRO] artigo {article.get('id')} ({article.get('title')}): {e}")

    (out_dir / "README.md").write_text("\n".join(index_lines), encoding="utf-8")

    print(f"\nConcluido: {count} artigos salvos em '{out_dir}'")
    if errors:
        print(f"{len(errors)} artigos falharam:")
        for aid, title, err in errors:
            print(f"  - {aid} ({title}): {err}")


if __name__ == "__main__":
    sys.exit(main())
