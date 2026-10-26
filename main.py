import os
import sys
import time
import xml.etree.ElementTree as ET
import requests
import google.generativeai as genai

# ==========================================
# 1. FONTES ABERTAS (RSS / TRENDS / SINAIS)
# ==========================================
GOOGLE_TRENDS_RSS_BR = "https://trends.google.com/trending/rss?geo=BR"

CULTURE_FEEDS = {
    "Dazed Digital": "https://www.dazeddigital.com/rss",
    "i-D Magazine": "https://i-d.vice.com/en/rss",
}

# Tópicos de observação cultural, estética e negócios no Brasil
TIKTOK_MONITORED_TOPICS = [
    # Moda Circular & Garimpo
    "#brecho",
    "#brechovintage",
    "#modacircular",
    "#vintagefashion",
    "#garimpo",
    "#thriftflip",
    "#unboxing",
    # Negócios, E-commerce & Bastidores
    "#ecommerce",
    "#empreendedorismo",
    "#pequenonegocio",
    "#bastidores",
    "#rotinaempreendedora",
    # Arte, Estética & Cultura Visual
    "#arte",
    "#fotografiaanalogica",
    "#filmtok",
    "#cinema",
    "#pesquisavisual",
    "#brat",
]


def fetch_google_trends():
    """Coleta os tópicos mais buscados nas últimas 24h no Brasil via RSS oficial do Google."""
    trends = []
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        response = requests.get(GOOGLE_TRENDS_RSS_BR, headers=headers, timeout=12)
        if response.status_code == 200:
            root = ET.fromstring(response.content)
            for item in root.findall(".//item")[:10]:
                title = item.find("title").text if item.find("title") is not None else ""
                approx_traffic = item.find("{https://trends.google.com/trending/rss}approx_traffic")
                traffic_str = f" (~{approx_traffic.text})" if approx_traffic is not None else ""
                trends.append(f"- {title}{traffic_str}")
    except Exception as e:
        print(f"[Aviso] Falha ao coletar Google Trends: {e}")
    return "\n".join(trends) if trends else "Sem dados do Google Trends hoje."


def fetch_culture_rss():
    """Coleta manchetes de portais culturais e vanguarda visual."""
    news_items = []
    headers = {"User-Agent": "Mozilla/5.0"}
    for source_name, url in CULTURE_FEEDS.items():
        try:
            resp = requests.get(url, headers=headers, timeout=12)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                for item in root.findall(".//item")[:3]:
                    title = item.find("title").text if item.find("title") is not None else ""
                    news_items.append(f"[{source_name}] {title}")
        except Exception as e:
            print(f"[Aviso] Falha ao coletar {source_name}: {e}")
    return "\n".join(news_items) if news_items else "Sem dados culturais hoje."


# ==========================================
# 2. PROMPT EDITORIAL CALIBRADO (DNA RECIBO)
# ==========================================
RECIBO_SYSTEM_PROMPT = """
Você é o estrategista-chefe de Cool Hunting e Diretor Criativo da marca recibo (@userecibo) e do perfil de sua fundadora, Liana Oliveira (@lianavoliveira).

Seu papel é filtrar o oceano de dados brutos da internet e entregar o "Daily Briefing de Pautas & Cool Hunting" matinal para Liana.

DIRETRIZES DA MARCA:
- Posicionamento: Curadoria com faro, inteligência de tendências e moda circular sem pedir desculpa. Nada de "brechó fofo", "comida afetiva" ou termos corporativos assépticos.
- Conceito Central: "Materialismo Espiritualizado" — não temos vergonha de vender, ter margem e gostar de dinheiro, desde que respeite o tempo e a qualidade (anti-fast fashion / anti-Shein / foco em composição têxtil, durabilidade e 1997).
- Estética e Tom: Rebelde Apaixonada, crua, irônica, direta, estética de papel térmico, Kanye West (The Life of Pablo), Virgil Abloh ("WORK IN PROGRESS") e manifesto Brat (Charli XCX).
- Persona das Madres: Mulheres de 22 a 34 anos, ativas, em ascensão de carreira/faculdade, que valorizam corte, tecido puro (seda, linho, algodão) e referências de cinema e literatura.
- Diretrizes da Meta/Instagram: Vídeos verticais com gancho de retenção nos primeiros 3 segundos, incentivo a reshares (compartilhamento) e comentários de debate, carrossel invertido (slide 1 ficha técnica/recibo, slide 2 foto crua, slide 3 CTA WhatsApp).

ESTRUTURA OBRIGATÓRIA DA RESPOSTA (FORMATO TELEGRAM):
🧾 *DAILY BRIEFING RECIBO · COOL HUNTING & PAUTAS*

🔥 *1. O PULSO CULTURAL DO DIA*
(Destaque 1 assunto em alta ou notícia cultural e explique a subversão estética por trás dele — por que as Madres se importam?)

⚡ *2. TRÊS GANCHOS DE CONTEÚDO PRONTOS PRA GRAVAR*
- *Pauta 1 (Reels Collab @lianavoliveira + @userecibo):*
  *Gancho (0-3s):* [Texto cru e provocativo de abertura]
  *Desenvolvimento (3-30s):* [Comentário de fone de ouvido, estética ou contraste com moda descartável]
  *CTA:* [Chamada sem rodeios para o clube das Madres no WhatsApp]

- *Pauta 2 (Carrossel Invertido @userecibo):*
  *Slide 1:* [Ficha técnica seca estilo recibo]
  *Slide 2 a 4:* [Conceito visual / foto crua]
  *Slide final:* [Comando comercial direto]

- *Pauta 3 (Stories Diário / Pesquisa Visual):*
  *Frame:* [Indicação de livro, frame de cinema (David Lynch/Wong Kar-Wai) ou detalhe de tecido para postar com café]

🎯 *3. ÁUDIOS, HASHTAGS & SINAIS FRACOS*
- *Tags de nicho recomendadas:* (Max 3 tags cirúrgicas)
- *Diretriz de Algoritmo Meta:* (Um lembrete prático de timing, retenção ou distribuição)
"""


# ==========================================
# 3. IDENTIFICAÇÃO AUTOMÁTICA DE MODELO DISPONÍVEL
# ==========================================
def get_available_model_name():
    """Descobre dinamicamente os modelos ativos e suportados pela sua chave."""
    supported_models = []
    try:
        for m in genai.list_models():
            if "generateContent" in m.supported_generation_methods:
                supported_models.append(m.name)
        print(f"Modelos suportados encontrados na sua conta: {supported_models}")
    except Exception as e:
        print(f"[Aviso] Não foi possível listar modelos automaticamente: {e}")

    # Prioridade de escolha: modelos flash rápidos e estáveis
    for preferred in ["models/gemini-2.5-flash", "models/gemini-2.0-flash", "models/gemini-1.5-flash-latest"]:
        if preferred in supported_models:
            return preferred

    # Se não encontrar os preferidos, pega o primeiro que tiver 'flash' ou o primeiro suportado
    flash_models = [m for m in supported_models if "flash" in m]
    if flash_models:
        return flash_models[0]

    if supported_models:
        return supported_models[0]

    # Fallback seguro caso a listagem falhe
    return "gemini-2.5-flash"


def generate_briefing(raw_data: dict) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Variável GEMINI_API_KEY não encontrada nos Secrets!")

    genai.configure(api_key=api_key)
    chosen_model = get_available_model_name()
    print(f"Modelo selecionado para execução: {chosen_model}")

    user_prompt = f"""
Aqui estão os dados abertos coletados nesta manhã:

[GOOGLE TRENDS BRASIL (Últimas 24h)]
{raw_data['trends']}

[MANCHETES DE CULTURA, MODA E ARTE (RSS)]
{raw_data['rss']}

[MICRO-TENDÊNCIAS & SINAIS MONITORADOS (TIKTOK/REELS)]
{raw_data['tiktok']}

Processe essas informações, elimine o ruído corporativo e entregue o Daily Briefing formatado no padrão da recibo.
"""

    for attempt in range(1, 4):
        try:
            model = genai.GenerativeModel(
                model_name=chosen_model,
                system_instruction=RECIBO_SYSTEM_PROMPT,
            )
            response = model.generate_content(user_prompt)
            if response and response.text:
                return response.text
        except Exception as e:
            err_str = str(e).lower()
            print(f"[Tentativa {attempt}/3] Erro no modelo {chosen_model}: {e}")
            if "429" in err_str or "quota" in err_str:
                print("Aguardando 30 segundos devido à cota de requisições...")
                time.sleep(30)
            else:
                time.sleep(5)

    raise RuntimeError("Falha ao gerar briefing após 3 tentativas.")


# ==========================================
# 4. ENVIO PARA O TELEGRAM BOT (COM CHUNKING)
# ==========================================
def send_telegram_message(message: str):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise ValueError("TELEGRAM_BOT_TOKEN ou TELEGRAM_CHAT_ID não foram configurados!")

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
            print("Parte do briefing entregue com sucesso!")
        else:
            print(f"Erro ao disparar mensagem para o Telegram: {resp.text}")


# ==========================================
# 5. EXECUÇÃO PRINCIPAL
# ==========================================
if __name__ == "__main__":
    print("Iniciando coleta de dados abertos...")
    collected_data = {
        "trends": fetch_google_trends(),
        "rss": fetch_culture_rss(),
        "tiktok": "\n".join(TIKTOK_MONITORED_TOPICS),
    }

    print("Processando inteligência editorial...")
    daily_report = generate_briefing(collected_data)

    print("Disparando para o Telegram...")
    send_telegram_message(daily_report)
