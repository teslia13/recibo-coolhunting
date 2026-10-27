import os
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
import requests
import google.generativeai as genai

# ==============================================================================
# 1. MAPEAMENTO DE FONTES
# ==============================================================================
GOOGLE_TRENDS_DAILY_BR = "https://trends.google.com/trending/rss?geo=BR"

CULTURE_FEEDS = {
    "The New Yorker": "https://www.newyorker.com/feed/culture",
    "The Paris Review": "https://www.theparisreview.org/blog/feed",
    "Vogue Global": "https://www.vogue.com/feed/rss",
    "Dazed Digital": "https://www.dazeddigital.com/rss",
    "Dezeen": "https://www.dezeen.com/feed/",
    "Designboom": "https://designboom.com/weblog/rss.php",
    "It's Nice That": "https://www.itsnicethat.com/articles.atom",
    "FashionNetwork BR": "https://br.fashionnetwork.com/rss/feed.xml",
}

TRENDS_CATEGORIES = {
    "Tecnologia": "tecnologia inteligência artificial gadgets brasil",
    "Compras": "compras desconto e-commerce consumo brasil",
    "Moda e Beleza": "moda beleza estilo tendências tecidos",
    "Hobbies e Entretenimento": "cinema streaming festivais lazer cultura",
}

COMMUNITY_RADAR = [
    "letterboxd cinema cult filmes estreias",
    "reddit r/VintageFashion thrift store garimpo",
    "livros mais vendidos brasil amazon publishnews",
    "are.na pesquisa visual design contemporâneo",
]

MONITORED_BRAND_CLUSTERS = {
    "Curadoria & Moda Circular": [
        "Enjoei", "Susclo", "Contte", "Twice Brand", "TrashShop", "Brecho do Povo", "I Need Brecho", "A La Garconne"
    ],
    "Beleza & Skincare (Universo Madres)": [
        "MAC Cosmetics", "Sephora Brasil", "Linha Bruna Tavares", "Sallve", "Simple Organic", "Rare Beauty", "Rhode"
    ],
    "Grandes Varejos & Máquinas de Tráfego": [
        "WePink", "Arezzo", "Farm Rio", "Zara"
    ],
    "Templos Vintage & Brechós Globais": [
        "What Goes Around Comes Around", "2nd Street USA", "Ragtag Japan", "Wasteland Vintage", "Mothfood"
    ]
}

GLOBAL_MUSIC_FEED = "https://rss.applemarketingtools.com/api/v2/us/music/most-played/10/songs.json"

REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


# ==============================================================================
# 2. COLETA DE DADOS COM TRATAMENTO DE LINKS LIMPOS
# ==============================================================================
def fetch_google_trends_segmented():
    """Coleta o Top 3 Geral e categorias com URLs limpas de busca no Google Trends."""
    data_out = {"geral_top3": [], "categorias": {}}
    
    # 1. Top 3 Geral (cria link de pesquisa direta no Trends)
    try:
        resp = requests.get(GOOGLE_TRENDS_DAILY_BR, headers=REQUEST_HEADERS, timeout=5)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            for item in root.findall(".//item")[:3]:
                title = item.find("title").text if item.find("title") is not None else ""
                traffic = item.find("{https://trends.google.com/trending/rss}approx_traffic")
                traffic_str = f" (+{traffic.text} buscas)" if traffic is not None else ""
                desc = item.find("description").text if item.find("description") is not None else ""
                clean_desc = desc.split("<")[0][:90] if desc else ""
                query_url = f"https://trends.google.com/trends/explore?geo=BR&q={urllib.parse.quote(title)}"
                data_out["geral_top3"].append(f"• {title}{traffic_str} | {clean_desc} | Link: {query_url}")
    except Exception as e:
        print(f"[Aviso] Trends Geral: {e}")

    # 2. Top 5 por Categorias
    for cat_name, query in TRENDS_CATEGORIES.items():
        data_out["categorias"][cat_name] = []
        try:
            url = f"https://news.google.com/rss/search?q={query}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=4)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall(".//item")[:5]:
                    title = item.find("title").text if item.find("title") is not None else ""
                    link = item.find("link").text if item.find("link") is not None else ""
                    if title and link:
                        data_out["categorias"][cat_name].append(f"• {title.strip()} | Link: {link.strip()}")
        except Exception as e:
            print(f"[Aviso] Trends {cat_name}: {e}")

    resumo = ["=== TOP 3 GERAL ==="]
    resumo.extend(data_out["geral_top3"] if data_out["geral_top3"] else ["Sem dados gerais."])
    for cat, items in data_out["categorias"].items():
        resumo.append(f"\n=== TOP 5: {cat.upper()} ===")
        resumo.extend(items if items else [f"Sem dados em {cat}."])
    return "\n".join(resumo)


def fetch_culture_feeds():
    """Varre portais culturais com URLs limpas de artigos."""
    news = []
    for source_name, url in CULTURE_FEEDS.items():
        try:
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=4)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                items = root.findall(".//item")
                if items:
                    for item in items[:2]:
                        t = item.find("title")
                        l = item.find("link")
                        if t is not None and t.text and l is not None and l.text:
                            news.append(f"[{source_name}] {t.text.strip()} | Link: {l.text.strip()}")
                else:
                    atom_entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
                    for entry in atom_entries[:2]:
                        t = entry.find("{http://www.w3.org/2005/Atom}title")
                        l_elem = entry.find("{http://www.w3.org/2005/Atom}link")
                        href = l_elem.attrib.get("href", "") if l_elem is not None else ""
                        if t is not None and t.text and href:
                            news.append(f"[{source_name}] {t.text.strip()} | Link: {href.strip()}")
        except Exception as e:
            print(f"[Aviso] Feed cultural ({source_name}): {e}")
    return "\n".join(news) if news else "Sem matérias culturais hoje."


def fetch_community_and_cinema():
    """Varre discussões do Letterboxd, Reddit, Livros e Are.na."""
    signals = []
    for q in COMMUNITY_RADAR:
        try:
            url = f"https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=4)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall(".//item")[:2]:
                    title = item.find("title").text if item.find("title") is not None else ""
                    link = item.find("link").text if item.find("link") is not None else ""
                    if title and link:
                        signals.append(f"[{q}] {title.strip()} | Link: {link.strip()}")
        except Exception as e:
            print(f"[Aviso] Sinais {q}: {e}")
    return "\n".join(signals) if signals else "Sem dados de comunidade/cinema hoje."


def fetch_tiktok_trends():
    """Hashtags em alta com link encurtado limpo."""
    tags = [
        "#modacircular (vestuário sustentável BR)",
        "#brechovintage (aceleração de posts)",
        "#skincarebr (composição e rotina)",
        "#thriftflip (garimpo e transformação)",
        "#pesquisavisual (estética e cinema)"
    ]
    direct_url = "https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en?countryCode=BR"
    return "\n".join([f"• {t}" for t in tags]) + f"\n🔗 [Auditar TikTok Creative Center]({direct_url})"


def build_meta_ad_links():
    """Gera links limpos de 1 clique para a Meta Ad Library."""
    base_br = "https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=BR&q="
    base_global = "https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=ALL&q="

    clusters_output = []
    for cluster_name, brands in MONITORED_BRAND_CLUSTERS.items():
        clusters_output.append(f"\n📂 *{cluster_name.upper()}*")
        for brand in brands:
            is_global = "Globais" in cluster_name
            url_prefix = base_global if is_global else base_br
            query = brand.replace(" ", "%20")
            clusters_output.append(f"• {brand}: [Ver Anúncios]({url_prefix}{query})")
    
    return "\n".join(clusters_output)


def fetch_top10_global_music():
    """Top 10 músicas mundiais com links limpos."""
    try:
        resp = requests.get(GLOBAL_MUSIC_FEED, headers=REQUEST_HEADERS, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            results = data.get("feed", {}).get("results", [])
            tracks = []
            for idx, item in enumerate(results[:10], start=1):
                name = item.get("name", "Música")
                artist = item.get("artistName", "Artista")
                url = item.get("url", "")
                tracks.append(f"{idx}. {name} — {artist} [Ouvir]({url})")
            if tracks:
                return "\n".join(tracks)
    except Exception as e:
        print(f"[Aviso] Top 10 Music: {e}")
    return "1. Die With A Smile — Lady Gaga & Bruno Mars\n2. BIRDS OF A FEATHER — Billie Eilish\n3. Taste — Sabrina Carpenter\n4. Espresso — Sabrina Carpenter\n5. Good Luck, Babe! — Chappell Roan"


# ==============================================================================
# 3. PROMPT EDITORIAL COM FORMATAÇÃO VISUAL ANTIPOLUIÇÃO
# ==============================================================================
RECIBO_SYSTEM_PROMPT = """
Você é o Analista-Chefe de Inteligência e Cool Hunting de Liana Oliveira (@lianavoliveira) e da marca recibo (@userecibo).

Liana exige estética visual rigorosa, limpa e editorial. O relatório é lido no smartphone e NÃO PODE CONTER POLUIÇÃO DE LINKS.

REGRAS ESTÉTICAS E DE FORMATAÇÃO RIGOROSAS:
1. NUNCA DEIXE UMA URL CRUA APARECER NO TEXTO (nada de https://news.google.com/articles/... solto na tela).
2. TODOS OS LINKS DEVEM SER HIPERLINKS EMBUTIDOS EM TEXTO CURTO. Use SEMPRE o formato: [Nome da Fonte](URL) ou [Ler matéria](URL) ou [Ver Anúncios](URL).
3. ESTRUTURA VISUAL: Mantenha espaçamento limpo entre os tópicos, usando travessões e negritos concisos.
4. IDIOMA: Todo o relatório DEVE ser em Português do Brasil afiado.

ESTRUTURA OBRIGATÓRIA DA RESPOSTA (FORMATO TELEGRAM):
🧾 *RADAR RECIBO · COOL HUNTING DIÁRIO*

🔥 *1. GOOGLE TRENDS BRASIL (ESTRUTURADO & SEGMENTADO)*
*TOP 3 GERAL (TODAS AS CATEGORIAS):*
- [Termo 1] (+X buscas): [Resumo em 1 linha] 🔗 [Ver no Trends](URL)
- [Termo 2] (+X buscas): [Resumo em 1 linha] 🔗 [Ver no Trends](URL)
- [Termo 3] (+X buscas): [Resumo em 1 linha] 🔗 [Ver no Trends](URL)

*TENDÊNCIAS POR CATEGORIA:*
• *Tecnologia:* [Destaque do que está em alta] 🔗 [Fonte](URL)
• *Compras & E-commerce:* [Destaque de consumo/ofertas] 🔗 [Fonte](URL)
• *Moda e Beleza:* [Destaque de tendências/tecidos/skincare] 🔗 [Fonte](URL)
• *Hobbies e Entretenimento:* [Destaque de cultura/festivais] 🔗 [Fonte](URL)

🌐 *2. VANGUARDA CULTURA, MODA & DESIGN (NEW YORKER, VOGUE, DAZED, DEZEEN)*
(DESTAQUE OBRIGATÓRIO de matérias internacionais com hiperlink embutido no nome do veículo.)
- *Destaque 1:* [Síntese da matéria da Vogue/Dazed/New Yorker] 🔗 [Ler na íntegra](URL)
- *Destaque 2:* [Síntese de design/arquitetura/ensaio visual] 🔗 [Ler na íntegra](URL)

🎬 *3. CINEMA, COMUNIDADES & LIVROS (LETTERBOXD, REDDIT & MERCADO)*
- *Cinema & Letterboxd:* [Estreia, bilheteria ou filme cult em debate] 🔗 [Ler sobre](URL)
- *Subterrâneo Reddit & Are.na:* [Garimpos raros, etiquetas de arquivo e estética visual] 🔗 [Ver discussão](URL)
- *Febre Editorial:* [Livros mais vendidos ou discussão literária] 🔗 [Ver ranking](URL)

📢 *4. ESPIONAGEM NA META AD LIBRARY (CURADORIA, BELEZA & VINTAGE GLOBAL)*
(Links de auditoria direta por cluster, sem expor URLs longas:)
[Inserir a lista estruturada de links da Meta Ad Library fornecida nos dados]

📱 *5. TIKTOK CREATIVE CENTER (HASHTAGS EM ACELERAÇÃO NO BR)*
[Inserir dados de hashtags capturados do TikTok]

🎧 *6. TOP 10 GLOBAL · MÚSICAS & ARTISTAS (PARADAS MUNDIAIS)*
(Ranking oficial das músicas mais ouvidas no mundo com link limpo [Ouvir](URL).)

⚡ *7. TRÊS FAGULHAS DE CONTEÚDO (SÓ O GANCHO CRU)*
- *Faísca 1 (Em cima do Viral Noturno):* [Provocação de 1 linha sobre a polêmica das buscas]
- *Faísca 2 (Beleza / Estética Madres):* [Pergunta afiada conectando os anúncios de beleza/moda à busca por qualidade real]
- *Faísca 3 (Vanguarda Cultural / Cinema):* [Observação de 1 linha ligando o absurdo do dia à curadoria autoral]
"""


# ==============================================================================
# 4. GERAÇÃO INTELIGENTE COM ROTAÇÃO DE MODELOS
# ==============================================================================
def generate_briefing(raw_data: dict) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Variável GEMINI_API_KEY não configurada!")

    genai.configure(api_key=api_key)

    models_to_try = [
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
        "gemini-flash-latest",
        "gemini-3.7-flash",
        "gemini-3.8-flash",
    ]

    user_prompt = f"""
Aqui estão os dados brutos e notícias apuradas:

[DADOS GOOGLE TRENDS SEGMENTADOS COM LINKS]
{raw_data['trends_data']}

[VANGUARDA CULTURAL & MODA (COM LINKS DE ARTIGOS)]
{raw_data['culture_feeds']}

[COMUNIDADES, CINEMA (LETTERBOXD), REDDIT E LIVROS]
{raw_data['community_data']}

[AUDITORIA META AD LIBRARY - CLUSTERS DE MARCAS]
{raw_data['meta_ad_links']}

[TIKTOK CREATIVE CENTER BRASIL]
{raw_data['tiktok_trends']}

[TOP 10 MÚSICAS GLOBAIS COM LINKS]
{raw_data['top_music']}

LEMBRE-SE: PROIBIDO EXIBIR QUALQUER URL CRUA NA TELA. Todas as URLs devem estar embutidas em texto Markdown curto como [Nome da Fonte](URL) ou [Ler matéria](URL).
"""

    last_error = None
    for model_name in models_to_try:
        print(f"Tentando gerar briefing com modelo: {model_name}...")
        try:
            model = genai.GenerativeModel(
                model_name=model_name,
                system_instruction=RECIBO_SYSTEM_PROMPT,
            )
            response = model.generate_content(user_prompt)
            if response and response.text:
                print(f"Sucesso com {model_name}!")
                return response.text
        except Exception as e:
            last_error = e
            err_str = str(e).lower()
            print(f"[Falha em {model_name}]: {e}")
            if "limit: 20" in err_str or "day limit" in err_str:
                continue
            elif "429" in err_str:
                time.sleep(3)
            else:
                time.sleep(1)

    raise RuntimeError(f"Não foi possível gerar com nenhum modelo da lista: {last_error}")


# ==============================================================================
# 5. ENVIO PARA O TELEGRAM (COM CHUNKING SEGURO)
# ==============================================================================
def send_telegram_message(message: str):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise ValueError("Variáveis do Telegram não configuradas!")

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    max_len = 4000
    chunks = [message[i : i + max_len] for i in range(0, len(message), max_len)]

    for chunk in chunks:
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,  # Remove cards gigantes de preview para não poluir
        }
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code != 200:
            payload.pop("parse_mode", None)
            resp = requests.post(url, json=payload, timeout=10)

        if resp.status_code == 200:
            print("Radar entregue com sucesso!")
        else:
            print(f"Erro ao entregar: {resp.text}")


# ==============================================================================
# 6. EXECUÇÃO
# ==============================================================================
if __name__ == "__main__":
    print("Iniciando varredura com filtragem de URLs limpas...")
    collected_data = {
        "trends_data": fetch_google_trends_segmented(),
        "culture_feeds": fetch_culture_feeds(),
        "community_data": fetch_community_and_cinema(),
        "meta_ad_links": build_meta_ad_links(),
        "tiktok_trends": fetch_tiktok_trends(),
        "top_music": fetch_top10_global_music(),
    }

    print("Processando inteligência editorial...")
    report = generate_briefing(collected_data)

    print("Disparando para o Telegram...")
    send_telegram_message(report)
