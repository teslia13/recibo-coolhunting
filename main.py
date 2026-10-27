import os
import sys
import time
import datetime
import urllib.parse
import xml.etree.ElementTree as ET
import requests
import google.generativeai as genai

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
    (1, 15, "Paris Men's & Haute Couture", "Global", "Moda", "Alta costura de inverno e silhuetas masculinas."),
    (1, 25, "Festival de Sundance", "Global", "Cinema", "Cinema independente e revelações autorais."),
    (2, 5, "Festival de Berlim (Berlinale)", "Global", "Cinema", "Cinema autoral e júri de vanguarda."),
    (2, 10, "New York Fashion Week (FW)", "Global", "Moda", "Prêt-à-porter comercial e novas marcas."),
    (2, 18, "London Fashion Week (FW)", "Global", "Moda", "Vanguarda britânica e alfaiataria jovem."),
    (2, 23, "Milan Fashion Week (FW)", "Global", "Moda", "Casas históricas italianas e nobreza de tecidos."),
    (2, 15, "BAFTA Film Awards", "Global", "Cinema", "Termômetro britânico para o circuito cinematográfico."),
    (3, 1, "Paris Fashion Week (FW)", "Global", "Moda", "Direções criativas das principais maisons mundiais."),
    (3, 5, "Oscar / Academy Awards", "Global", "Cinema", "Principal palco de figurinos e glamour de Hollywood."),
    (4, 5, "SP-Arte (São Paulo)", "Brasil", "Arte/Design", "Feira de arte contemporânea e mobiliário autoral."),
    (4, 15, "Salone del Mobile Milano", "Global", "Design", "Semana internacional de design e pesquisa de materiais."),
    (4, 20, "SPFW (Edição 1)", "Brasil", "Moda", "Abertura do calendário de moda nacional e proporções de passarela."),
    (5, 1, "Met Gala", "Global", "Moda/Arte", "Abertura da mostra do Costume Institute no Met."),
    (5, 5, "Prêmio Pulitzer", "Global", "Literatura", "Consagração no mercado editorial e jornalístico."),
    (5, 12, "Festival de Cannes", "Global", "Cinema", "O maior tapete vermelho e disputa pela Palma de Ouro."),
    (5, 20, "DFB Festival (Dragão Fashion)", "Brasil", "Moda", "Moda autoral e pesquisa têxtil no Nordeste."),
    (6, 2, "CASACOR São Paulo", "Brasil", "Arquitetura/Design", "Tendências de interiores, texturas espaciais e arte aplicada."),
    (6, 12, "Pitti Uomo & Milan Men's", "Global", "Moda", "Alfaiataria clássica de rua e vestuário funcional."),
    (6, 18, "Art Basel (Suíça)", "Global", "Arte", "Feira matriz do mercado global de arte contemporânea."),
    (7, 5, "Paris Haute Couture (Inverno)", "Global", "Moda", "Alta costura, bordados de ateliê e técnicas manuais."),
    (7, 10, "Casa de Criadores (Edição 1)", "Brasil", "Moda", "Laboratório nacional de anti-design e streetwear."),
    (7, 20, "FLIP (Festa Literária de Paraty)", "Brasil", "Literatura", "Encontros literários e debates editoriais contemporâneos."),
    (8, 12, "Festival de Cinema de Gramado", "Brasil", "Cinema", "Audiovisual brasileiro na serra gaúcha."),
    (8, 28, "Festival de Cinema de Veneza", "Global", "Cinema", "Tapete vermelho no Lido e corridas de premiação."),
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
