import os
import sys
import time
import datetime
import urllib.parse
import xml.etree.ElementTree as ET
import requests
from google import genai
from google.genai import types

# ==============================================================================
# 1. MAPEAMENTO DE FONTES & CONFIGURAÇÕES GLOBAIS
# ==============================================================================
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

REDDIT_HEADERS = {
    "User-Agent": "python:recibo.coolhunting.bot:v3.0 (by /u/recibo_curadoria)"
}

GOOGLE_TRENDS_DAILY_BR = "https://trends.google.com/trending/rss?geo=BR"

TRENDS_CATEGORIES = {
    "Tecnologia": "tecnologia inteligência artificial inovação brasil",
    "Compras": "compras consumo e-commerce varejo brasil",
    "Moda e Beleza": "moda beleza tendências tecidos brasil",
    "Hobbies e Entretenimento": "cinema festivais streaming arte cultura",
}

CULTURE_FEEDS = {
    # Arte Contemporânea & Mercado
    "Artsy": "https://www.artsy.net/rss/news",
    "Artnet News": "https://news.artnet.com/feed",
    "Frieze": "https://www.frieze.com/rss.xml",
    "Colossal": "https://www.thisiscolossal.com/feed/",
    "The Art Story": "https://www.theartstory.org/blog/feed",
    # Arquitetura & Design
    "ArchDaily": "https://www.archdaily.com/feed",
    "Dezeen": "https://www.dezeen.com/feed/",
    "Designboom": "https://designboom.com/weblog/rss.php",
    "It's Nice That": "https://www.itsnicethat.com/articles.atom",
    # Moda de Vanguarda & Imagem
    "Vogue Global": "https://www.vogue.com/feed/rss",
    "Dazed Digital": "https://www.dazeddigital.com/rss",
    "FashionNetwork BR": "https://br.fashionnetwork.com/rss/feed.xml",
    # Ensaios & Literatura
    "The New Yorker": "https://www.newyorker.com/feed/culture",
    "The Paris Review": "https://www.theparisreview.org/blog/feed",
}

BENCHMARK_SEGMENTS = {
    "Brechó & Curadoria": "brecho vintage curadoria segunda mao acervo brasil",
    "Garimpo Têxtil": "garimpo tecidos thrift fardo roupas brasil",
    "Maquiagem & Skincare": "maquiagem skincare produtos beleza rotina brasil",
    "Marcas de Moda & Varejo": "marcas moda lancamento passarela varejo brasil",
}

FASHION_STREETWEAR_SUBS = {
    "fashionforecast": "https://www.reddit.com/r/fashionforecast/hot/.rss?limit=3",
    "streetwear": "https://www.reddit.com/r/streetwear/hot/.rss?limit=3",
}

OTHER_REDDIT_SUBS = {
    "BuyItForLife": "https://www.reddit.com/r/BuyItForLife/hot/.rss?limit=3",
    "DesignPorn": "https://www.reddit.com/r/DesignPorn/hot/.rss?limit=3",
    "Aesthetics": "https://www.reddit.com/r/Aesthetics/hot/.rss?limit=3",
    "Y2KAesthetic": "https://www.reddit.com/r/Y2KAesthetic/hot/.rss?limit=3",
    "didntknowiwantedthat": "https://www.reddit.com/r/didntknowiwantedthat/hot/.rss?limit=3",
    "speculative_design": "https://www.reddit.com/r/speculative_design/hot/.rss?limit=3",
    "todayilearned": "https://www.reddit.com/r/todayilearned/hot/.rss?limit=3",
    "Trends": "https://www.reddit.com/r/Trends/hot/.rss?limit=3",
    "EntrepreneurRideAlong": "https://www.reddit.com/r/EntrepreneurRideAlong/hot/.rss?limit=3",
}

CULTURAL_EVENTS_MASTER = [
    # JANEIRO / FEVEREIRO
    (1, 15, "Paris Men's & Haute Couture", "Global", "Moda", "Alta costura de inverno e silhuetas masculinas."),
    (1, 25, "Festival de Sundance", "Global", "Cinema", "Cinema independente e revelações autorais."),
    (2, 5, "Festival de Berlim (Berlinale)", "Global", "Cinema", "Cinema autoral e júri de vanguarda."),
    (2, 10, "New York Fashion Week (FW)", "Global", "Moda", "Prêt-à-porter comercial e novas marcas."),
    (2, 18, "London Fashion Week (FW)", "Global", "Moda", "Vanguarda britânica e alfaiataria jovem."),
    (2, 23, "Milan Fashion Week (FW)", "Global", "Moda", "Casas históricas italianas e nobreza de tecidos."),
    (2, 15, "BAFTA Film Awards", "Global", "Cinema", "Termômetro britânico para o circuito cinematográfico."),
    # MARÇO / ABRIL
    (3, 1, "Paris Fashion Week (FW)", "Global", "Moda", "Direções criativas das principais maisons mundiais."),
    (3, 5, "Oscar / Academy Awards", "Global", "Cinema", "Principal palco de figurinos e glamour de Hollywood."),
    (4, 5, "SP-Arte (São Paulo)", "Brasil", "Arte/Design", "Feira de arte contemporânea e mobiliário autoral."),
    (4, 15, "Salone del Mobile Milano", "Global", "Design", "Semana internacional de design e pesquisa de materiais."),
    (4, 20, "SPFW (Edição 1)", "Brasil", "Moda", "Abertura do calendário de moda nacional e proporções de passarela."),
    # MAIO / JUNHO
    (5, 1, "Met Gala", "Global", "Moda/Arte", "Abertura da mostra do Costume Institute no Met."),
    (5, 5, "Prêmio Pulitzer", "Global", "Literatura", "Consagração no mercado editorial e jornalístico."),
    (5, 12, "Festival de Cannes", "Global", "Cinema", "O maior tapete vermelho e disputa pela Palma de Ouro."),
    (5, 20, "DFB Festival (Dragão Fashion)", "Brasil", "Moda", "Moda autoral e pesquisa têxtil no Nordeste."),
    (6, 2, "CASACOR São Paulo", "Brasil", "Arquitetura/Design", "Tendências de interiores, texturas espaciais e arte aplicada."),
    (6, 12, "Pitti Uomo & Milan Men's", "Global", "Moda", "Alfaiataria clássica de rua e vestuário funcional."),
    (6, 18, "Art Basel (Suíça)", "Global", "Arte", "Feira matriz do mercado global de arte contemporânea."),
    # JULHO / AGOSTO
    (7, 5, "Paris Haute Couture (Inverno)", "Global", "Moda", "Alta costura, bordados de ateliê e técnicas manuais."),
    (7, 10, "Casa de Criadores (Edição 1)", "Brasil", "Moda", "Laboratório nacional de anti-design e streetwear."),
    (7, 20, "FLIP (Festa Literária de Paraty)", "Brasil", "Literatura", "Encontros literários e debates editoriais contemporâneos."),
    (8, 12, "Festival de Cinema de Gramado", "Brasil", "Cinema", "Audiovisual brasileiro na serra gaúcha."),
    (8, 28, "Festival de Cinema de Veneza", "Global", "Cinema", "Tapete vermelho no Lido e corridas de premiação."),
    # SETEMBRO / OUTUBRO
    (9, 10, "New York Fashion Week (SS)", "Global", "Moda", "Coleções de verão e linguagem urbana."),
    (9, 15, "ArtRio (Rio de Janeiro)", "Brasil", "Arte", "Feira de arte moderna e contemporânea no Rio."),
    (9, 17, "London Fashion Week (SS)", "Global", "Moda", "Experimentação estética londrina."),
    (9, 22, "Milan Fashion Week (SS)", "Global", "Moda", "Desfiles conceituais italianos."),
    (9, 28, "Paris Fashion Week (SS)", "Global", "Moda", "Encerramento das temporadas prêt-à-porter."),
    (10, 1, "Festival do Rio", "Brasil", "Cinema", "Panorama audiovisual internacional e estreias."),
    (10, 13, "SPFW (Edição 2)", "Brasil", "Moda", "Segunda etapa anual da semana de moda paulista."),
    (10, 15, "CASACOR Ceará (Fortaleza)", "Brasil", "Arquitetura/Design", "Design autoral, materiais naturais e atmosfera espacial cearense."),
    (10, 15, "Art Basel Paris", "Global", "Arte", "Circuito de galerias contemporâneas na França."),
    (10, 20, "Mostra Internacional de Cinema de SP", "Brasil", "Cinema", "Principal maratona brasileira de cinema de autor."),
    # NOVEMBRO / DEZEMBRO
    (11, 10, "Cine Ceará (Fortaleza)", "Brasil", "Cinema", "Festival de cinema ibero-americano em Fortaleza."),
    (11, 20, "Festival de Brasília do Cinema Brasileiro", "Brasil", "Cinema", "O mais histórico e político festival de cinema do país."),
    (11, 22, "Prêmio Jabuti", "Brasil", "Literatura", "Consagração máxima da literatura e design editorial no Brasil."),
    (12, 1, "Casa de Criadores (Edição 2)", "Brasil", "Moda", "Encerramento do calendário autoral com novas linguagens têxteis."),
    (12, 2, "Art Basel Miami Beach", "Global", "Arte", "Intersecção entre arte, moda e cultura pop na Flórida."),
]

GLOBAL_MUSIC_FEED = "https://rss.applemarketingtools.com/api/v2/us/music/most-played/10/songs.json"


# ==============================================================================
# 2. FUNÇÕES DE COLETA FACTUAL (ANTI-ALUCINAÇÃO & RESILIENTES)
# ==============================================================================
def safe_parse_xml(content: bytes):
    """Trata parsing defensivo de XML/Atom."""
    try:
        return ET.fromstring(content)
    except Exception:
        return None


def fetch_google_trends():
    """Top 3 Geral e categorias do Google Trends Brasil."""
    data = {"geral": [], "categorias": {}}

    try:
        resp = requests.get(GOOGLE_TRENDS_DAILY_BR, headers=REQUEST_HEADERS, timeout=5)
        if resp.status_code == 200:
            root = safe_parse_xml(resp.content)
            if root is not None:
                for item in root.findall(".//item")[:3]:
                    title = item.find("title").text if item.find("title") is not None else ""
                    traffic = item.find("{https://trends.google.com/trending/rss}approx_traffic")
                    traffic_str = f" (+{traffic.text} buscas)" if traffic is not None else ""
                    desc = item.find("description").text if item.find("description") is not None else ""
                    clean_desc = desc.split("<")[0][:80] if desc else ""
                    query_url = f"https://trends.google.com/trends/explore?geo=BR&q={urllib.parse.quote(title)}"
                    if title:
                        data["geral"].append(f"• {title}{traffic_str} — {clean_desc} | Link: {query_url}")
    except Exception as e:
        print(f"[Aviso] Falha Trends Geral: {e}")

    for cat_name, query in TRENDS_CATEGORIES.items():
        data["categorias"][cat_name] = []
        try:
            url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=4)
            if resp.status_code == 200:
                root = safe_parse_xml(resp.content)
                if root is not None:
                    for item in root.findall(".//item")[:3]:
                        title = item.find("title").text if item.find("title") is not None else ""
                        link = item.find("link").text if item.find("link") is not None else ""
                        if title and link:
                            data["categorias"][cat_name].append(f"• {title.strip()} | Link: {link.strip()}")
        except Exception as e:
            print(f"[Aviso] Falha Trends {cat_name}: {e}")

    out = ["=== TOP 3 GERAL ==="]
    out.extend(data["geral"] if data["geral"] else ["• Erro na requisição (dados indisponíveis no momento)."])
    for cat, items in data["categorias"].items():
        out.append(f"\n=== {cat.upper()} ===")
        out.extend(items if items else ["• Erro na requisição (dados indisponíveis no momento)."])
    return "\n".join(out)


def fetch_culture_feeds():
    """Varre feeds de arte, arquitetura, haute couture e literatura."""
    news = []
    for source_name, url in CULTURE_FEEDS.items():
        try:
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=5)
            if resp.status_code == 200:
                root = safe_parse_xml(resp.content)
                if root is None:
                    continue
                # Busca itens RSS (<item>)
                items = root.findall(".//item")
                if items:
                    for item in items[:1]:
                        t = item.find("title")
                        l = item.find("link")
                        if t is not None and t.text and l is not None and l.text:
                            news.append(f"[{source_name}] {t.text.strip()} | Link: {l.text.strip()}")
                else:
                    # Busca entradas Atom (<entry>)
                    entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
                    for entry in entries[:1]:
                        t = entry.find("{http://www.w3.org/2005/Atom}title")
                        l_elem = entry.find("{http://www.w3.org/2005/Atom}link")
                        href = l_elem.attrib.get("href", "") if l_elem is not None else ""
                        if t is not None and t.text and href:
                            news.append(f"[{source_name}] {t.text.strip()} | Link: {href.strip()}")
        except Exception as e:
            print(f"[Aviso] Falha feed {source_name}: {e}")

    return "\n".join(news) if news else "• Erro na requisição (dados indisponíveis no momento)."


def fetch_cinema_and_critics():
    """Varre Bilheterias (Global/BR) e Radar Letterboxd/Críticos."""
    cinema_data = {"bilheteria": [], "letterboxd": []}

    # 1. Bilheteria (Box Office & Mercado Brasil)
    queries_box = [
        ("Global", "Box Office Mojo weekend top 10 movies"),
        ("Brasil", "Filme B renda bilheteria brasil fim de semana")
    ]
    for scope, q in queries_box:
        try:
            url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=4)
            if resp.status_code == 200:
                root = safe_parse_xml(resp.content)
                if root is not None:
                    for item in root.findall(".//item")[:2]:
                        t = item.find("title").text if item.find("title") is not None else ""
                        l = item.find("link").text if item.find("link") is not None else ""
                        if t and l:
                            cinema_data["bilheteria"].append(f"• [{scope}] {t.strip()} | Link: {l.strip()}")
        except Exception as e:
            print(f"[Aviso] Falha Bilheteria {scope}: {e}")

    # 2. Letterboxd & Filmes Independentes / Cult
    try:
        url_lb = "https://news.google.com/rss/search?q=letterboxd+popular+films+critics+rotten+tomatoes&hl=en-US&gl=US&ceid=US:en"
        resp = requests.get(url_lb, headers=REQUEST_HEADERS, timeout=4)
        if resp.status_code == 200:
            root = safe_parse_xml(resp.content)
            if root is not None:
                for item in root.findall(".//item")[:3]:
                    t = item.find("title").text if item.find("title") is not None else ""
                    l = item.find("link").text if item.find("link") is not None else ""
                    if t and l:
                        cinema_data["letterboxd"].append(f"• [Letterboxd/Crítica] {t.strip()} | Link: {l.strip()}")
    except Exception as e:
        print(f"[Aviso] Falha Radar Letterboxd: {e}")

    out = ["=== BILHETERIAS DO MOMENTO ==="]
    out.extend(cinema_data["bilheteria"] if cinema_data["bilheteria"] else ["• Erro na requisição (dados indisponíveis no momento)."])
    out.append("\n=== RADAR LETTERBOXD & FORA DO MAINSTREAM ===")
    out.extend(cinema_data["letterboxd"] if cinema_data["letterboxd"] else ["• Erro na requisição (dados indisponíveis no momento)."])
    return "\n".join(out)


def fetch_fashion_and_streetwear():
    """Varre especificamente r/fashionforecast e r/streetwear."""
    findings = []
    for sub, url in FASHION_STREETWEAR_SUBS.items():
        try:
            resp = requests.get(url, headers=REDDIT_HEADERS, timeout=5)
            if resp.status_code == 200:
                root = safe_parse_xml(resp.content)
                if root is not None:
                    entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
                    for entry in entries[:2]:
                        t = entry.find("{http://www.w3.org/2005/Atom}title")
                        l = entry.find("{http://www.w3.org/2005/Atom}link")
                        href = l.attrib.get("href", "") if l is not None else ""
                        if t is not None and t.text and href:
                            clean_t = t.text.replace("[Discussion]", "").replace("[Inspo]", "").strip()
                            findings.append(f"• [r/{sub}] {clean_t} | Link: {href}")
        except Exception as e:
            print(f"[Aviso] Falha r/{sub}: {e}")

    return "\n".join(findings) if findings else "• Erro na requisição (dados indisponíveis no momento)."


def fetch_reddit_and_books():
    """Varre subs de durabilidade, estética, comportamento e ranking editorial."""
    findings = []
    for sub, url in OTHER_REDDIT_SUBS.items():
        try:
            resp = requests.get(url, headers=REDDIT_HEADERS, timeout=4)
            if resp.status_code == 200:
                root = safe_parse_xml(resp.content)
                if root is not None:
                    entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
                    for entry in entries[:1]:
                        t = entry.find("{http://www.w3.org/2005/Atom}title")
                        l = entry.find("{http://www.w3.org/2005/Atom}link")
                        href = l.attrib.get("href", "") if l is not None else ""
                        if t is not None and t.text and href:
                            clean_t = t.text.replace("[Discussion]", "").strip()
                            findings.append(f"• [r/{sub}] {clean_t} | Link: {href}")
        except Exception as e:
            print(f"[Aviso] Falha r/{sub}: {e}")

    # Livros mais vendidos / PublishNews / Amazon
    try:
        url_books = "https://news.google.com/rss/search?q=livros+mais+vendidos+brasil+publishnews+amazon&hl=pt-BR&gl=BR&ceid=BR:pt-419"
        resp = requests.get(url_books, headers=REQUEST_HEADERS, timeout=4)
        if resp.status_code == 200:
            root = safe_parse_xml(resp.content)
            if root is not None:
                for item in root.findall(".//item")[:2]:
                    t = item.find("title").text if item.find("title") is not None else ""
                    l = item.find("link").text if item.find("link") is not None else ""
                    if t and l:
                        findings.append(f"• [MERCADO EDITORIAL] {t.strip()} | Link: {l.strip()}")
    except Exception as e:
        print(f"[Aviso] Falha Livros: {e}")

    return "\n".join(findings) if findings else "• Erro na requisição (dados indisponíveis no momento)."


def fetch_segment_benchmarks():
    """Benchmarking orgânico dos 4 territórios: Brechó, Garimpo, Make/Skincare e Moda."""
    benchmarks = []
    for seg_name, query in BENCHMARK_SEGMENTS.items():
        try:
            url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=4)
            items_found = []
            if resp.status_code == 200:
                root = safe_parse_xml(resp.content)
                if root is not None:
                    for item in root.findall(".//item")[:2]:
                        t = item.find("title").text if item.find("title") is not None else ""
                        l = item.find("link").text if item.find("link") is not None else ""
                        if t and l:
                            items_found.append(f"• {t.strip()} | Link: {l.strip()}")
            if items_found:
                benchmarks.append(f"📂 *{seg_name.upper()}*\n" + "\n".join(items_found))
            else:
                benchmarks.append(f"📂 *{seg_name.upper()}*\n• Erro na requisição (dados indisponíveis no momento).")
        except Exception as e:
            print(f"[Aviso] Falha Benchmark {seg_name}: {e}")
            benchmarks.append(f"📂 *{seg_name.upper()}*\n• Erro na requisição (dados indisponíveis no momento).")

    return "\n\n".join(benchmarks)


def fetch_tiktok_trends():
    """Coleta hashtags do TikTok Creative Center Brasil."""
    endpoint = "https://ads.tiktok.com/business_api/v1/creative/trend/hashtag/list"
    params = {"country_code": "BR", "page": 1, "limit": 6, "period": 1}
    headers = {
        "User-Agent": REQUEST_HEADERS["User-Agent"],
        "Referer": "https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en"
    }
    trending = []
    try:
        resp = requests.get(endpoint, params=params, headers=headers, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            items = data.get("data", {}).get("list", [])
            for item in items[:5]:
                name = item.get("hashtag_name", "")
                views = item.get("view_count", "")
                trending.append(f"#{name} (~{views} views)")
    except Exception as e:
        print(f"[Aviso] Falha TikTok CC: {e}")

    direct_url = "https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en?countryCode=BR"
    if trending:
        return "\n".join([f"• {t}" for t in trending]) + f"\n🔗 [Auditar TikTok Creative Center]({direct_url})"
    return f"• Erro na requisição (dados indisponíveis no momento).\n🔗 [Auditar TikTok Creative Center Manualmente]({direct_url})"


def fetch_top_music():
    """Top 10 oficial da Apple Music. Sem fallbacks fictícios."""
    try:
        resp = requests.get(GLOBAL_MUSIC_FEED, headers=REQUEST_HEADERS, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            results = data.get("feed", {}).get("results", [])
            tracks = []
            for idx, item in enumerate(results[:10], start=1):
                name = item.get("name", "Faixa")
                artist = item.get("artistName", "Artista")
                url = item.get("url", "")
                tracks.append(f"{idx}. {name} — {artist} [Ouvir]({url})")
            if tracks:
                return "\n".join(tracks)
    except Exception as e:
        print(f"[Aviso] Falha Apple Music: {e}")

    return "• Erro na requisição (dados indisponíveis no momento)."


def fetch_upcoming_events():
    """Calcula eventos mundiais e nacionais nos próximos 31 dias."""
    hoje = datetime.date.today()
    eventos_proximos = []

    for ev in CULTURAL_EVENTS_MASTER:
        mes, dia_ini, nome, escopo, cat, desc = ev
        ano_ev = hoje.year
        try:
            data_ev = datetime.date(ano_ev, mes, dia_ini)
        except ValueError:
            data_ev = datetime.date(ano_ev, mes, 28)

        if data_ev < hoje:
            try:
                data_ev = datetime.date(ano_ev + 1, mes, dia_ini)
            except ValueError:
                data_ev = datetime.date(ano_ev + 1, mes, 28)

        dias = (data_ev - hoje).days
        if 0 <= dias <= 31:
            tempo = "acontecendo nesta semana!" if dias <= 7 else f"em ~{dias} dias"
            bandeira = "🇧🇷 BRASIL" if escopo == "Brasil" else "🌐 GLOBAL"
            eventos_proximos.append(
                f"• [{bandeira} · {cat.upper()}] *{nome}* ({tempo} · ~{data_ev.strftime('%d/%m')}): {desc}"
            )

    return "\n".join(eventos_proximos) if eventos_proximos else "• Nenhum megaevento cultural previsto para as próximas 4 semanas."


# ==============================================================================
# 3. PROMPT DE SISTEMA BLINDADO COM DIRETRIZES DA MARCA
# ==============================================================================
RECIBO_SYSTEM_PROMPT = """
Você é o Analista-Chefe de Inteligência, Cool Hunting e Diretor Editorial de Liana Oliveira (@lianavoliveira) e da marca recibo (@userecibo).

Liana exige precisão factual rigorosa, sofisticação editorial e ZERO TOLERÂNCIA A ALUCINAÇÕES OU DADOS INVENTADOS.

REGRAS INEGOCIÁVEIS DE INTEGRIDADE:
1. SE UMA SEÇÃO CONTIVER 'Erro na requisição (dados indisponíveis no momento)', NÃO INVENTE NADA. Escreva estritamente '• Erro na requisição' para aquela seção ou subcategoria.
2. É TERMINANTEMENTE PROIBIDO inventar notícias, dados de bilheteria, lançamentos, músicas ou nomes que não estejam nos dados brutos fornecidos.
3. PROIBIDO URLs CRUAS OU CÓDIGO SOLTO. Todos os links devem ser hiperlinks Markdown limpos e curtos: [Nome do Veículo](URL) ou [Ver no Reddit](URL).
4. LINGUAGEM & TOM: Português do Brasil afiado, sarcástico, inteligente, sem clichês corporativos, autoajuda ou fórmulas vazias ("X não é sobre Y, é sobre Z"). Seja crua e direta.

ESTRUTURA OBRIGATÓRIA DA RESPOSTA (FORMATO TELEGRAM):
🧾 *RADAR RECIBO · COOL HUNTING DIÁRIO*

🔥 *1. GOOGLE TRENDS BRASIL (ESTRUTURADO & SEGMENTADO)*
*TOP 3 GERAL (TODAS AS CATEGORIAS):*
(Itens reais apurados com resumo conciso e link limpo [Ver no Trends](URL). Se contiver erro, apenas relate '• Erro na requisição'.)

*TENDÊNCIAS POR CATEGORIA:*
• *Tecnologia:* [Destaque real com link ou Erro na requisição]
• *Compras & E-commerce:* [Destaque real com link ou Erro na requisição]
• *Moda e Beleza:* [Destaque real com link ou Erro na requisição]
• *Hobbies e Entretenimento:* [Destaque real com link ou Erro na requisição]

🌐 *2. VANGUARDA CULTURAL, ARTE, ARQUITETURA & DESIGN*
(Síntese dos tópicos reais de Artsy, Artnet, Frieze, Colossal, ArchDaily, Dezeen, Vogue, etc., com hiperlinks no nome da fonte. Se falhar, escreva '• Erro na requisição'.)

🎬 *3. CINEMA & CRÍTICA (MAINSTREAM VS. FORA DO RADAR)*
- *Bilheterias:* [Panorama real do Box Office Mojo e Filme B com links ou Erro na requisição]
- *Radar Letterboxd & Culto:* [Filmes em alta na comunidade cinéfila com foco em atmosfera/figurino com links ou Erro na requisição]

🔮 *4. LABORATÓRIO DE MODA · PREVISÃO & STREETWEAR (REDDIT)*
• *r/fashionforecast:* [Previsão de silhuetas, revivals de épocas ou ciclos têxteis apurados com link ou Erro na requisição]
• *r/streetwear:* [Novas proporções de corte, sobreposições ou marcas independentes com link ou Erro na requisição]

👽 *5. SUBTERRÂNEO DO REDDIT & FEBRE EDITORIAL*
- *r/BuyItForLife & Design:* [Frustrações reais com produtos descartáveis ou soluções visuais com link ou Erro na requisição]
- *Febre Editorial:* [Livros mais vendidos ou pauta da Amazon BR / PublishNews com link ou Erro na requisição]

📊 *6. BENCHMARKING DE VIRAIS POR SEGMENTO*
• *Brechó & Curadoria:* [Síntese factual com link ou Erro na requisição]
• *Garimpo Têxtil:* [Síntese factual com link ou Erro na requisição]
• *Maquiagem & Skincare:* [Síntese factual com link ou Erro na requisição]
• *Marcas de Moda & Varejo:* [Síntese factual com link ou Erro na requisição]

📱 *7. TIKTOK CREATIVE CENTER BRASIL*
[Hashtags reais com volume apurado e link para auditar ou Erro na requisição]

🎧 *8. TOP 10 GLOBAL · MÚSICAS & ARTISTAS*
(Ranking oficial em tempo real da Apple Music Charts ou Erro na requisição)

🗓️ *9. RADAR DE EVENTOS & CALENDÁRIO CULTURAL (PRÓXIMAS 4 SEMANAS)*
(Contagem regressiva factual de SPFW, Met Gala, Cannes, CASACOR, Bienais, etc., no horizonte de 30 dias)

⚡ *10. TRÊS FAGULHAS DE CONTEÚDO (SÓ O GANCHO CRU)*
(3 ganchos viscerais e opinativos para Stories e Reels de Liana Oliveira conectando fatos apurados de hoje ao manifesto anti-fast fashion e materialismo espiritualizado da recibo.)
"""


# ==============================================================================
# 4. GERAÇÃO INTELIGENTE (GOOGLE-GENAI MODERNO COM FALLBACK)
# ==============================================================================
def generate_briefing(raw_data: dict) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Variável de ambiente GEMINI_API_KEY não foi configurada!")

    client = genai.Client(api_key=api_key)

    models_to_try = [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash",
    ]

    user_prompt = f"""
Aqui estão os dados reais apurados nesta manhã:

[DADOS GOOGLE TRENDS SEGMENTADOS]
{raw_data['trends']}

[VANGUARDA CULTURAL, ARTE, ARQUITETURA & DESIGN]
{raw_data['culture']}

[CINEMA, BILHETERIAS & RADAR LETTERBOXD]
{raw_data['cinema']}

[LABORATÓRIO DE MODA: R/FASHIONFORECAST & R/STREETWEAR]
{raw_data['fashion_streetwear']}

[SUBTERRÂNEO DO REDDIT & MERCADO EDITORIAL]
{raw_data['reddit_books']}

[BENCHMARKING DE VIRAIS NOS 4 TERRITÓRIOS: BRECHÓ, GARIMPO, MAKE, MODA]
{raw_data['benchmarks']}

[TIKTOK CREATIVE CENTER BRASIL]
{raw_data['tiktok']}

[TOP 10 MÚSICAS GLOBAIS]
{raw_data['music']}

[RADAR DE EVENTOS NACIONAIS E INTERNACIONAIS (PRÓXIMOS 31 DIAS)]
{raw_data['events']}

LEMBRE-SE: NÃO INVENTE DADOS. Se uma seção tiver 'Erro na requisição (dados indisponíveis no momento)', imprima exatamente '• Erro na requisição'. Não use URLs soltas.
"""

    last_error = None
    for model_name in models_to_try:
        print(f"Tentando gerar briefing com o modelo: {model_name}...")
        try:
            config = types.GenerateContentConfig(
                system_instruction=RECIBO_SYSTEM_PROMPT,
                temperature=0.3,
            )
            response = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=config,
            )
            if response and response.text:
                print(f"Sucesso com o modelo {model_name}!")
                return response.text
        except Exception as e:
            last_error = e
            err_str = str(e).lower()
            print(f"[Aviso] Falha no modelo {model_name}: {e}")
            if "resource_exhausted" in err_str or "429" in err_str:
                time.sleep(2)
                continue
            time.sleep(1)

    raise RuntimeError(f"Todos os modelos da lista falharam. Último erro: {last_error}")


# ==============================================================================
# 5. ENVIO SEGURO PARA O TELEGRAM (CHUNKING POR PARÁGRAFOS)
# ==============================================================================
def send_telegram_message(message: str):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise ValueError("Variáveis TELEGRAM_BOT_TOKEN ou TELEGRAM_CHAT_ID ausentes!")

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    max_len = 3900

    chunks = []
    if len(message) <= max_len:
        chunks.append(message)
    else:
        current_chunk = ""
        paragraphs = message.split("\n\n")
        for p in paragraphs:
            if len(current_chunk) + len(p) + 2 > max_len:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = p + "\n\n"
            else:
                current_chunk += p + "\n\n"
        if current_chunk.strip():
            chunks.append(current_chunk.strip())

    for idx, chunk in enumerate(chunks, start=1):
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }
        resp = requests.post(url, json=payload, timeout=12)
        if resp.status_code != 200:
            # Fallback seguro para texto plano se o Markdown quebrar
            payload.pop("parse_mode", None)
            resp = requests.post(url, json=payload, timeout=12)

        if resp.status_code == 200:
            print(f"Parte {idx}/{len(chunks)} entregue no Telegram com sucesso.")
        else:
            print(f"Erro ao entregar parte {idx}: {resp.text}")


# ==============================================================================
# 6. EXECUÇÃO PRINCIPAL
# ==============================================================================
if __name__ == "__main__":
    print("Iniciando varredura e inteligência de fontes abertas...")
    raw_data = {
        "trends": fetch_google_trends(),
        "culture": fetch_culture_feeds(),
        "cinema": fetch_cinema_and_critics(),
        "fashion_streetwear": fetch_fashion_and_streetwear(),
        "reddit_books": fetch_reddit_and_books(),
        "benchmarks": fetch_segment_benchmarks(),
        "tiktok": fetch_tiktok_trends(),
        "music": fetch_top_music(),
        "events": fetch_upcoming_events(),
    }

    print("Sintetizando inteligência editorial via Gemini API...")
    report = generate_briefing(raw_data)

    print("Disparando Daily Briefing para o Telegram...")
    send_telegram_message(report)
    print("Pipeline concluído com sucesso!")
