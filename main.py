import os
import sys
import time
import xml.etree.ElementTree as ET
import requests
import google.generativeai as genai

# ==============================================================================
# 1. COLETA DE DADOS: O VIRAL (BRASIL) & O NICHADO (ESTRANGEIRO / VANGUARDA)
# ==============================================================================
GOOGLE_TRENDS_DAILY_BR = "https://trends.google.com/trending/rss?geo=BR"

# Repositórios culturais estrangeiros e nacionais de vanguarda
GLOBAL_CULTURE_FEEDS = {
    # Moda, Vanguarda e Streetwear Global
    "Dazed": "https://www.dazeddigital.com/rss",
    "Hypebeast": "https://hypebeast.com/feed",
    "Vogue Global": "https://www.vogue.com/feed/rss",
    "FashionNetwork BR": "https://br.fashionnetwork.com/rss/feed.xml",
    # Design, Arquitetura e Artes Visuais
    "It's Nice That": "https://www.itsnicethat.com/articles.atom",
    "Dezeen": "https://www.dezeen.com/feed/",
    "Designboom": "https://www.designboom.com/weblog/rss.php",
    # Ensaio, Literatura e Crítica Cultural
    "The New Yorker": "https://www.newyorker.com/feed/culture",
    "The Paris Review": "https://www.theparisreview.org/blog/feed",
}

# Consultas de nicho e relatórios de inteligência de consumo
NICHE_RADAR_QUERIES = [
    "WGSN trend forecast",
    "Business of Fashion",
    "brecho vintage garimpo",
    "moda circular sustentabilidade tecido",
    "estetica brat anti-design",
    "micro trends tiktok fashion",
]


def fetch_viral_brazil():
    """Coleta o que já explodiu em buscas e virais populares no Brasil nas últimas 24h."""
    virals = []
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        resp = requests.get(GOOGLE_TRENDS_DAILY_BR, headers=headers, timeout=12)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            for item in root.findall(".//item")[:10]:
                title = item.find("title").text if item.find("title") is not None else ""
                approx_traffic = item.find("{https://trends.google.com/trending/rss}approx_traffic")
                traffic_str = f" (~{approx_traffic.text} buscas)" if approx_traffic is not None else ""
                description = item.find("description").text if item.find("description") is not None else ""
                clean_desc = description.split("<")[0][:140] if description else ""
                virals.append(f"• {title}{traffic_str} — {clean_desc}")
    except Exception as e:
        print(f"[Aviso] Falha ao coletar Google Trends: {e}")
    return "\n".join(virals) if virals else "Sem dados do Google Trends hoje."


def fetch_global_niche_feeds():
    """Varre publicações de vanguarda internacionais para detectar o que ainda é nicho."""
    niche_news = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for source_name, url in GLOBAL_CULTURE_FEEDS.items():
        try:
            resp = requests.get(url, headers=headers, timeout=6)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
                for item in items[:2]:
                    title_elem = item.find("title") or item.find("{http://www.w3.org/2005/Atom}title")
                    if title_elem is not None and title_elem.text:
                        niche_news.append(f"[{source_name}] {title_elem.text.strip()}")
        except Exception as e:
            print(f"[Aviso] Falha ao coletar {source_name}: {e}")
    return "\n".join(niche_news) if niche_news else "Sem notícias internacionais hoje."


def fetch_micro_trend_signals():
    """Coleta o que os radares e institutos de tendências estão debatendo na web aberta."""
    signals = []
    headers = {"User-Agent": "Mozilla/5.0"}
    for query in NICHE_RADAR_QUERIES:
        try:
            url = f"https://news.google.com/rss/search?q={query}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            resp = requests.get(url, headers=headers, timeout=6)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall(".//item")[:2]:
                    title = item.find("title").text if item.find("title") is not None else ""
                    if title:
                        signals.append(f"[{query}] {title.strip()}")
        except Exception as e:
            print(f"[Aviso] Falha ao coletar {query}: {e}")
    return "\n".join(signals) if signals else "Sem sinais de micro-tendências hoje."


# ==============================================================================
# 2. PROMPT EDITORIAL: O VIRAL VS. O NICHADO (TOTALMENTE EM PT-BR)
# ==============================================================================
RECIBO_SYSTEM_PROMPT = """
Você é o Analista-Chefe de Inteligência e Cool Hunting de Liana Oliveira (@lianavoliveira) e da marca recibo (@userecibo).

Liana é a curadora, diretora criativa e a voz autêntica da marca. Ela NÃO quer que você escreva roteiros, posts prontos, cópias mastigadas ou carrosséis. A originalidade, a acidez, as conexões de cinema/literatura e a estética vêm 100% dela.

O SEU PAPEL É APENAS ENTREGAR OS FATOS BRUTOS DIVIDIDOS EM DOIS EIXOS ESTRATÉGICOS:
1. O QUE ESTÁ VIRALIZANDO / VIRALIZADO: Assuntos em explosão de massa no Brasil para Liana surfar na onda (Stories de opinião, cortes rápidos, pitacos).
2. O QUE ESTÁ NICHADO / SUBTERRÂNEO: Tendências emergentes, ensaios e manchetes do circuito internacional (Dazed, Vogue, New Yorker, Dezeen, Paris Review, Hypebeast, etc.) para Liana ser a porta-voz pioneira antes de virar moda óbvia no Brasil.

REGRAS DE OURO:
- IDIOMA: Toda a resposta DEVE ser entregue estritamente em PORTUGUÊS DO BRASIL fluente, natural e afiado. Mesmo que a manchete ou sinal venha em inglês de veículos estrangeiros, traduza o fato e explique seu significado em português.
- TOM: Sem jargão corporativo, sem emojis festivos em excesso, sem clichês de publicidade.
- OBJETIVIDADE: Entregue apenas o fato real apurado e 3 fagulhas/ganchos curtos no final.

ESTRUTURA OBRIGATÓRIA DA RESPOSTA (FORMATO TELEGRAM):
🧾 *RADAR RECIBO · COOL HUNTING DIÁRIO*

🌊 *1. O QUE ESTÁ VIRAL / VIRALIZADO (SURFAR NA ONDA)*
(Destaque 2 ou 3 assuntos que explodiram em buscas/discussões no Brasil hoje. Cite o fato real, volume de busca e a polêmica popular por trás.)

🔮 *2. O QUE AINDA É NICHO / SUBTERRÂNEO (SER A PORTA-VOZ)*
(Destaque 2 ou 3 sinais apurados nas publicações estrangeiras de vanguarda — Vogue, New Yorker, Dazed, Dezeen, Paris Review, etc. Explique em português o que essa notícia/estética representa antes de virar massa no Brasil.)

⚡ *3. TRÊS FAGULHAS DE CONTEÚDO (SÓ O GANCHO CRU)*
- *Faísca 1 (Em cima do Viral):* [Uma pergunta ou provocação de 1 linha para surfar na onda do assunto mais falado de hoje com acidez]
- *Faísca 2 (Em cima do Nicho):* [Uma provocação de 1 linha introduzindo o conceito internacional que quase ninguém viu ainda no Brasil]
- *Faísca 3 (Qualidade/Materialismo):* [Uma observação curta conectando o comportamento de consumo atual ao valor do que dura]
"""


# ==============================================================================
# 3. GERAÇÃO VIA GEMINI API (MODELO ATIVO)
# ==============================================================================
def generate_briefing(raw_data: dict) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Variável GEMINI_API_KEY não configurada!")

    genai.configure(api_key=api_key)

    models_to_try = [
        "gemini-3.8-flash",
        "gemini-flash-latest",
        "gemini-3.7-flash",
    ]

    user_prompt = f"""
Aqui estão os fatos brutos rastreados nesta manhã:

[DADOS DE ALTA VIRALIZAÇÃO NO BRASIL (GOOGLE TRENDS 24H)]
{raw_data['virals_br']}

[FONTES INTERNACIONAIS DE VANGUARDA E CULTURA VISUAL (RSS ESTRANGEIROS)]
{raw_data['global_feeds']}

[MICRO-TENDÊNCIAS, RELATÓRIOS E SINAIS DE NICHO]
{raw_data['niche_signals']}

Traduza e processe tudo para Português do Brasil. Estruture o relatório separando claramente o que é onda viral para surfar e o que é nicho internacional para antecipar como porta-voz.
"""

    last_error = None
    for model_name in models_to_try:
        print(f"Processando radar com {model_name}...")
        for attempt in range(1, 4):
            try:
                model = genai.GenerativeModel(
                    model_name=model_name,
                    system_instruction=RECIBO_SYSTEM_PROMPT,
                )
                response = model.generate_content(user_prompt)
                if response and response.text:
                    return response.text
            except Exception as e:
                last_error = e
                err_text = str(e).lower()
                print(f"[Tentativa {attempt}/3] Falha em {model_name}: {e}")
                if "429" in err_text or "quota" in err_text:
                    print("Aguardando 30s por limite de requisições...")
                    time.sleep(30)
                else:
                    time.sleep(5)

    raise RuntimeError(f"Erro em todos os modelos: {last_error}")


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
        resp = requests.post(url, json=payload, timeout=20)
        if resp.status_code != 200:
            payload.pop("parse_mode", None)
            resp = requests.post(url, json=payload, timeout=20)

        if resp.status_code == 200:
            print("Radar entregue com sucesso!")
        else:
            print(f"Erro ao entregar: {resp.text}")


# ==============================================================================
# 5. EXECUÇÃO
# ==============================================================================
if __name__ == "__main__":
    print("Coletando virais do Brasil e sinais de nicho globais...")
    collected_data = {
        "virals_br": fetch_viral_brazil(),
        "global_feeds": fetch_global_niche_feeds(),
        "niche_signals": fetch_micro_trend_signals(),
    }

    print("Processando inteligência e tradução para PT-BR...")
    report = generate_briefing(collected_data)

    print("Disparando para o Telegram...")
    send_telegram_message(report)
