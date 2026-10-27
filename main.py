import os
import sys
import time
import xml.etree.ElementTree as ET
import requests
import google.generativeai as genai

# ==============================================================================
# 1. FONTES: GOOGLE TRENDS NOTURNO, CULTURA, LIVROS, CINEMA E META ADS
# ==============================================================================
GOOGLE_TRENDS_DAILY_BR = "https://trends.google.com/trending/rss?geo=BR"

GLOBAL_CULTURE_FEEDS = {
    "Dazed": "https://www.dazeddigital.com/rss",
    "Hypebeast": "https://hypebeast.com/feed",
    "Vogue Global": "https://www.vogue.com/feed/rss",
    "FashionNetwork BR": "https://br.fashionnetwork.com/rss/feed.xml",
    "The New Yorker": "https://www.newyorker.com/feed/culture",
}

CULTURAL_RADAR_QUERIES = [
    # Cinema & Festivais
    "bilheteria cinema brasil lançamentos",
    "festival de cinema cannes mostras",
    # Mercado Editorial & Livros
    "livros mais vendidos brasil amazon publishnews",
    # Movimento comercial
    "brecho vintage anúncios criativos instagram",
]

REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def fetch_google_trends_last_12h():
    """TOP 5 buscas do Google Brasil no recorte noturno (19h às 07h BRT)."""
    trends = []
    try:
        resp = requests.get(GOOGLE_TRENDS_DAILY_BR, headers=REQUEST_HEADERS, timeout=5)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            for item in root.findall(".//item")[:5]:
                title = item.find("title").text if item.find("title") is not None else ""
                link = item.find("link").text if item.find("link") is not None else ""
                approx_traffic = item.find("{https://trends.google.com/trending/rss}approx_traffic")
                traffic_str = f" (+{approx_traffic.text} buscas)" if approx_traffic is not None else ""
                description = item.find("description").text if item.find("description") is not None else ""
                clean_desc = description.split("<")[0][:120] if description else ""
                trends.append(f"• {title}{traffic_str} | Resumo: {clean_desc} | Link: {link}")
    except Exception as e:
        print(f"[Aviso] Falha Google Trends: {e}")
    return "\n".join(trends) if trends else "Sem dados do Google Trends nas últimas 12h."


def fetch_cultural_radar():
    """Coleta dados de cinema, festivais e livros mais vendidos."""
    signals = []
    for query in CULTURAL_RADAR_QUERIES:
        try:
            url = f"https://news.google.com/rss/search?q={query}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=4)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall(".//item")[:2]:
                    title = item.find("title").text if item.find("title") is not None else ""
                    link = item.find("link").text if item.find("link") is not None else ""
                    if title and link:
                        signals.append(f"[{query}] {title.strip()} | Link: {link.strip()}")
        except Exception as e:
            print(f"[Aviso] Falha em {query}: {e}")
    return "\n".join(signals) if signals else "Sem novidades de cinema/livros hoje."


def fetch_global_niche_feeds():
    """Varre publicações de vanguarda internacionais capturando link original."""
    niche_news = []
    for source_name, url in GLOBAL_CULTURE_FEEDS.items():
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
                            niche_news.append(f"[{source_name}] {t.text.strip()} | Link: {l.text.strip()}")
                else:
                    atom_entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
                    for entry in atom_entries[:2]:
                        t = entry.find("{http://www.w3.org/2005/Atom}title")
                        l_elem = entry.find("{http://www.w3.org/2005/Atom}link")
                        href = l_elem.attrib.get("href", "") if l_elem is not None else ""
                        if t is not None and t.text and href:
                            niche_news.append(f"[{source_name}] {t.text.strip()} | Link: {href.strip()}")
        except Exception as e:
            print(f"[Aviso] Feed lento ({source_name}): {e}")
    return "\n".join(niche_news) if niche_news else "Sem notícias internacionais hoje."


# ==============================================================================
# 2. PROMPT EDITORIAL: GOOGLE NOTURNO + CINEMA + LIVROS + ÁUDIO BIZARRO
# ==============================================================================
RECIBO_SYSTEM_PROMPT = """
Você é o Analista-Chefe de Inteligência e Cool Hunting de Liana Oliveira (@lianavoliveira) e da marca recibo (@userecibo).

Liana é a curadora, diretora criativa, cinéfila e leitora crítica. Ela não quer roteirinhos infantis ou carrosséis mastigados. Ela quer fatos brutos com links diretos para ler na íntegra e exercer seu olhar autoral nos Stories e Reels.

ESTRUTURA OBRIGATÓRIA DA RESPOSTA (FORMATO TELEGRAM):
🧾 *RADAR RECIBO · COOL HUNTING DIÁRIO*

🔥 *1. TOP 5 GOOGLE TRENDS BRASIL (JANELA NOTURNA 19H-07H)*
(Os 5 assuntos mais buscados e comentados da noite/madrugada no Brasil. Mostre o termo, volume aproximado, por que explodiu e link.)
- *1. [Termo]* (+X buscas): [Resumo] 🔗 [Link da fonte]
- *2. [Termo]* (+X buscas): [Resumo] 🔗 [Link da fonte]
- *3. [Termo]* (+X buscas): [Resumo] 🔗 [Link da fonte]
- *4. [Termo]* (+X buscas): [Resumo] 🔗 [Link da fonte]
- *5. [Termo]* (+X buscas): [Resumo] 🔗 [Link da fonte]

🎬 *2. TELA GRANDE · CINEMA, FESTIVAIS & BILHETERIAS*
(Destaque 1 ou 2 novidades reais de estreias, festivais de cinema como Cannes/Veneza/Mostra ou arrecadação de bilheteria para Liana comentar a estética, o figurino ou a atmosfera.)
- *Fato/Estreia:* [O filme, bilheteria ou notícia de cinema] 🔗 [Link da matéria]

📚 *3. FEBRE EDITORIAL · LIVROS & MERCADO (AMAZON / PUBLISHNEWS)*
(O que está em alta no mercado editorial brasileiro ou no ranking de mais vendidos. Pode ser literatura densa ou autoajuda corporativa rasa para Liana ironizar.)
- *Destaque Literário:* [Título / Fenômeno de vendas] 🔗 [Link da fonte]

📢 *4. RADAR META & O ÁUDIO BIZARRO DO MOMENTO*
- *Anúncios no Instagram:* [O que as marcas de moda/brechó estão impulsionando na Meta Ad Library]
  🔗 [Auditar Biblioteca de Anúncios ao Vivo](https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=BR&q=brecho%20vintage%20curadoria)
- *O Áudio Bizarro em Alta (Para Detonar):* [Aponte qual formato de áudio/música tosca está saturando os Reels hoje e o motivo pelo qual as Madres devem rir ou passar longe]

⚡ *5. TRÊS FAGULHAS DE CONTEÚDO (SÓ O GANCHO CRU)*
- *Faísca 1 (Em cima do Viral Noturno):* [Provocação de 1 linha sobre a polêmica das buscas]
- *Faísca 2 (Cinema / Literatura):* [Pergunta afiada conectando o filme ou livro do dia ao comportamento de consumo/estética]
- *Faísca 3 (Crítica Cultural/Recibo):* [Observação ácida de 1 linha ligando o absurdo do dia ao valor da roupa que dura]
"""


# ==============================================================================
# 3. GERAÇÃO INTELIGENTE (EVITA QUOTA EXCEEDED 429)
# ==============================================================================
def generate_briefing(raw_data: dict) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Variável GEMINI_API_KEY não configurada!")

    genai.configure(api_key=api_key)

    # Ordem estratégica: prioriza modelos com alta cota diária (1.500 req/dia)
    # antes de tentar o 3.8 (que tem apenas 20 req/dia no Free Tier)
    models_to_try = [
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
        "gemini-flash-latest",
        "gemini-3.7-flash",
        "gemini-3.8-flash",
    ]

    user_prompt = f"""
Aqui estão os dados brutos apurados nesta manhã:

[TOP 5 BUSCAS GOOGLE BRASIL (19H-07H COM LINKS)]
{raw_data['trends_12h']}

[CINEMA, BILHETERIAS, FESTIVAIS, LIVROS MAIS VENDIDOS E ANÚNCIOS]
{raw_data['cultural_radar']}

[FONTES EDITORIAIS INTERNACIONAIS (COM LINKS ORIGINAIS)]
{raw_data['global_feeds']}

Gere o relatório em Português do Brasil seguindo a estrutura com Cinema, Livros, o Top 5 Noturno e o Áudio Bizarro para criticar, sempre anexando os links originais.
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
            # Se for cota diária excedida (exceeded your current quota / 20 req),
            # pula direto para o próximo modelo sem esperar segundos à toa
            if "limit: 20" in err_str or "day limit" in err_str:
                print(f"Cota diária de {model_name} esgotada. Tentando modelo alternativo...")
                continue
            elif "429" in err_str:
                time.sleep(3)
            else:
                time.sleep(1)

    raise RuntimeError(f"Não foi possível gerar com nenhum modelo da lista: {last_error}")


# ==============================================================================
# 4. ENVIO PARA O TELEGRAM (COM CHUNKING SEGURO)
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
            "disable_web_page_preview": True,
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
# 5. EXECUÇÃO
# ==============================================================================
if __name__ == "__main__":
    print("Coletando Top 5 noturno, cinema, livros e feeds internacionais...")
    collected_data = {
        "trends_12h": fetch_google_trends_last_12h(),
        "cultural_radar": fetch_cultural_radar(),
        "global_feeds": fetch_global_niche_feeds(),
    }

    print("Processando inteligência editorial...")
    report = generate_briefing(collected_data)

    print("Disparando para o Telegram...")
    send_telegram_message(report)
