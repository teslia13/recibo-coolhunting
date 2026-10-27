# 🧾 Recibo Cool Hunting · Daily Intelligence Pipeline

Pipeline automatizado e gratuito de inteligência de tendências e *cool hunting* cultural desenvolvido para **Liana Oliveira** (@lianavoliveira) e a marca **recibo** (@userecibo).

O sistema roda diariamente de forma autônoma em nuvem via **GitHub Actions**, sintetiza sinais factuais com a **Google Gemini API** e entrega um relatório analítico e estético direto no **Telegram** todas as manhãs às **07:00 BRT**.

---

## 📡 Fontes Monitoradas & Arquitetura

1. **Google Trends Brasil (Últimas 12h):**
   - Top 3 buscas gerais com volume e link direto de exploração.
   - Top 5 segmentado por categorias: *Tecnologia, Compras & E-commerce, Moda e Beleza, Hobbies e Entretenimento*.

2. **Vanguarda Cultural & Editorial Global:**
   - *The New Yorker, Vogue Global, Dazed Digital, Dezeen, Designboom, It's Nice That, The Paris Review e FashionNetwork BR*.

3. **Cinema, Literatura & Redutos de Pesquisa:**
   - Lançamentos e debates de figurino/cultura no *Letterboxd*.
   - Mercado editorial e ranking de mais vendidos (*Amazon Brasil / PublishNews*).
   - Garimpos e arquivo têxtil no *Reddit (r/VintageFashion)* e *Are.na*.

4. **Espionagem Comercial (Meta Ad Library):**
   - Links diretos parametrizados para auditoria de anúncios ativos no Instagram em 4 clusters:
     - *Curadoria & Segunda Mão:* Enjoei, Susclo, Conttê, Twice Brand, TrashShop, Brechó do Povo, I Need Brechó, À La Garçonne.
     - *Beleza & Skincare das Madres:* MAC, Sephora, Linha Bruna Tavares, Sallve, Simple Organic, Rare Beauty, Rhode.
     - *Grandes Varejos:* WePink, Arezzo, Farm Rio, Zara.
     - *Templos Vintage Mundiais:* What Goes Around Comes Around, 2nd Street USA, Ragtag Japan, Wasteland, Mothfood.

5. **TikTok Creative Center:**
   - Aceleração real de hashtags de moda, estética e vestuário no Brasil nas últimas 24h.

6. **Música Global:**
   - Top 10 oficial de faixas e artistas mais ouvidos no mundo (via Apple Music Charts).

---

## ⚙️ Stack Técnica

- **Linguagem:** Python 3.12
- **Orquestrador:** GitHub Actions (CRON: `0 10 * * *` = 07:00 Horário de Brasília)
- **IA Curadora:** Google Gemini API (SDK `google-generativeai` com rotação inteligente de modelos)
- **Disparo:** Telegram Bot API (com chunking e modo antipoluição de links)

---

## 🔐 Variáveis de Ambiente (Secrets no GitHub)

Cadastradas em `Settings > Secrets and variables > Actions`:
- `GEMINI_API_KEY`: Chave de API do Google AI Studio.
- `TELEGRAM_BOT_TOKEN`: Token gerado pelo @BotFather.
- `TELEGRAM_CHAT_ID`: ID numérico do chat privado no Telegram.
