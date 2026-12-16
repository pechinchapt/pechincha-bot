# Pechincha PT — bot de promoções (versão Portugal)

Baseado no bot gratuito do vídeo do Kenzo Nakagawa e adaptado a Portugal. Do telemóvel, no trabalho, reencaminhas uma promoção ou mandas um link ao **@pechinchapt_bot**. O bot faz o resto: cria o **teu link de afiliado**, gera a **imagem com o preço**, escreve o texto e publica no **Telegram, Facebook e Instagram**.

## O que mudou em relação ao original (e porquê)

Li os 234 comentários do vídeo. Estas são as queixas mais repetidas e o que foi feito a cada uma:

| Queixa nos comentários | Solução nesta versão |
|---|---|
| "Faz para WhatsApp" (33 comentários) | Não existe forma oficial de publicar em canais de WhatsApp por bot; as alternativas não oficiais levam a contas banidas. Ficou de fora. Facebook e Instagram foram acrescentados pela via oficial (API da Meta). |
| "O bot não envia / não encontra ofertas" (18) | A causa era o Mercado Livre e o scraping da Amazon, que se partem e são bloqueados. Esta versão **não faz scraping**: trabalha com o que tu mandas, com o AliExpress oficial e, mais tarde, com a API oficial da Amazon. Há também o comando **/diagnostico**, que diz exatamente o que está mal (bot sem permissões, token expirado, pausado, fora do horário, últimos erros). |
| "Erros de ligação ao Mercado Livre" (15) | O Mercado Livre e a Shopee não existem em Portugal, por isso foram removidos. Ficam a Amazon.es e o AliExpress. |
| "Amazon diz que não sou elegível" | A API da Amazon só abre depois de 10 vendas em 30 dias. Esta versão **não precisa dela**: faz o link com a tua tag a partir de qualquer link (amazon.es, amzn.eu ou amzn.to). |
| "Tenho de deixar o PC ligado / quero VPS" (o comentário com mais gostos) | Inclui um guia para correr num servidor 24 h (grátis ou cerca de 4 €/mês), mais um Dockerfile e um serviço Linux. |
| "Dá para mudar os 45 min / 3 posts?" | Muda-se pelo Telegram: `/ritmo 4`, `/pausa`, `/retomar`, `/redes`. Não precisas de mexer em ficheiros. |
| "Erros na instalação, uv, Smart App Control" | Deixou de usar `uv` e Playwright. O `INICIAR-WINDOWS.bat` usa o Python normal e reinicia o bot sozinho se ele parar. |
| "Não funciona no Mac/Linux" | Há o `iniciar.sh` para Mac/Linux. |
| "Ofertas repetidas / fracas" | O bot não repete o mesmo produto durante 7 dias. Tem também desconto mínimo, palavras bloqueadas e mostra o motivo sempre que recusa uma oferta. |
| "Queria imagem/story" | Cada post leva uma imagem de 1080×1080 com a foto, o preço e o selo de desconto, pronta para o Instagram. |

E os pedidos que me fizeste:
- **Imagem com o preço** (o link vai no texto)
- **Texto simples e de confiança**: preço, "Compra na Amazon.es · pagamento seguro", data do preço e aviso de afiliado
- **Urgência honesta**: "⏳ Os preços mudam a qualquer momento" ou "preço mais baixo de sempre", nunca contadores falsos
- **Tudo automático a partir do trabalho**, incluindo **vários links de uma vez**: um por linha
- **Notas e tarefas**: `/nota`, `/notas`, `/feito`
- **Métricas**: `/estado` mostra publicações por rede, membros e seguidores com a evolução, e a fila
- **Top 10 de hoje**: publicado e **fixado** no canal todos os dias às 21:30, e também no Facebook. Para o publicar já, usa `/top10`.
- **Demora a publicar vários**: explicado em baixo

### Porque demorava a publicar quando mandavas mais do que um link?
O programa do ambiente de trabalho só lia o Telegram de 60 em 60 segundos e esperava **10 minutos** entre publicações. Com 5 links, isso dava quase uma hora. Este bot recebe as mensagens no momento e responde logo com a posição na fila e a hora prevista ("sai por volta das 14:32"). As publicações saem com um intervalo de 4 minutos, que podes mudar com `/ritmo` (`/ritmo 0` publica tudo seguido). O intervalo existe de propósito: rajadas de posts fazem as pessoas silenciar o canal, e o Facebook e o Instagram tratam-nas como spam.

### Comparação com outras lojas
Comparar preços automaticamente obrigaria a fazer scraping de outras lojas, o que é proibido e se parte com frequência. Há um botão opcional **"🔎 Comparar preços"**, que abre a pesquisa do produto no KuantoKusta. Liga-se com `botao_comparar: true` no `config.yaml`. Atenção: o botão leva pessoas para fora do teu link e pode baixar as comissões.

---

## A app (painel)

Ao abrir o `INICIAR-WINDOWS.bat`, o painel abre sozinho no navegador em **http://localhost:8765**. É lá que fazes tudo:
- **Início:** publicações por dia, crescimento do canal, Top de hoje e onde ver as vendas
- **Adicionar links:** cola um ou vários links e vão para a fila
- **Fila:** pré-visualizar a imagem e o texto, publicar já, tirar, pausar
- **Publicadas:** histórico com o estado em cada rede
- **Integrações:** Telegram, Facebook e Instagram, Amazon, AliExpress. As chaves ficam só no teu PC.
- **Definições:** ritmo, horário, redes, urgência, Top 10, busca automática
- **Redes sociais:** seguidores, interações, taxa de engajamento, melhores horas e top posts de cada rede (atualiza de 3 em 3 horas)
- **Marketing:** calendário semanal de tarefas (às 09:05 chegam ao Telegram), metas, fases do crescimento, o que fazer e não fazer, ideias
- **Notas** e **Diagnóstico**

A janela preta é o motor e tem de ficar aberta (pode estar minimizada). Num servidor, o painel abre-se de qualquer lado com palavra-passe (`PAINEL_HOST=0.0.0.0` + `PAINEL_SENHA` no `.env`).

## Instalar no Windows (10 minutos)

1. Instala o **Python** em python.org/downloads. No instalador, marca **"Add python.exe to PATH"**.
2. Descompacta esta pasta, por exemplo para `Documentos\pechincha-bot`.
3. Faz duplo clique em **INICIAR-WINDOWS.bat**. Da primeira vez abre-se o ficheiro `.env` no Bloco de Notas:
   - `TELEGRAM_BOT_TOKEN`: o token do @pechinchapt_bot (está na conversa com o @BotFather)
   - grava e fecha
4. No Telegram, manda **/id** ao @pechinchapt_bot. Copia o número para `TELEGRAM_OWNER_ID` no `.env` e volta a abrir o `.bat`.
5. **Facebook + Instagram**: numa janela de comandos dentro da pasta, corre
   `.venv\Scripts\python -m ofertas meta-token`
   e cola o App ID, o App Secret e o token do Graph API Explorer. O comando guarda no `.env` o token **permanente** da Página e o id do Instagram. O App Secret e o token de utilizador não ficam guardados.
6. Manda **/diagnostico** ao bot. Tudo verde? Reencaminha uma promoção e vê-a sair.

Para veres como fica a imagem sem publicar nada: `.venv\Scripts\python -m ofertas exemplo` (cria o `exemplo.jpg`).

## Ligado 24 horas sem o teu PC (recomendado)

O bot é leve (cerca de 60 MB de memória). Duas opções:
- **Oracle Cloud "Always Free"**: grátis para sempre, mas o registo pede cartão e às vezes não há máquinas disponíveis.
- **Hetzner, Contabo ou outro VPS**: cerca de 4 €/mês, em 2 minutos.

Num servidor Ubuntu:
```bash
sudo apt update && sudo apt install -y python3-venv git unzip
# envia a pasta (ex.: com WinSCP) para /home/ubuntu/pechincha-bot e copia o teu .env
cd ~/pechincha-bot && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
sudo cp pechincha-bot.service /etc/systemd/system/
sudo systemctl enable --now pechincha-bot
journalctl -u pechincha-bot -f      # ver o que está a fazer
```
O bot passa a arrancar sozinho e a reiniciar se cair. **Importante:** só pode haver um bot ligado de cada vez. Se o ligares no servidor, fecha-o no PC.

## Comandos (no privado do bot)
`/estado` · `/fila` · `/ritmo 4` · `/pausa` · `/retomar` · `/redes` · `/top10` · `/nota texto` · `/notas` · `/feito 3` · `/limparfila` · `/diagnostico` · `/id`

Só tu (o `TELEGRAM_OWNER_ID`) controlas o bot. Mensagens de outras pessoas são ignoradas.

## Regras da Amazon que o bot cumpre sozinho
- Preço sempre acompanhado de "visto a dd/mm às hh:mm". O bot **não publica** preços com mais de 6 horas.
- Aviso "Enquanto Afiliado da Amazon, recebo comissões por compras qualificadas." e `#publicidade` em todos os posts
- Nunca abre páginas da Amazon: nada de scraping nem de histórico de preços próprio
- Posts reencaminhados com mais de 1 hora pedem a tua confirmação antes de sair
- Opcional: tags diferentes para o Facebook e o Instagram (`AMAZON_TAG_FACEBOOK`, `AMAZON_TAG_INSTAGRAM`), para veres no relatório da Amazon que rede vende mais. O Telegram não mostra cliques, por isso esta é a forma de medir.

## Quando tiveres 10 vendas (Creators API) ou a API do AliExpress
Preenche as chaves no `.env` e põe `ativa: true` em `fontes:` no `config.yaml`. A partir daí o bot também procura promoções sozinho, de hora a hora, e põe as melhores na fila.
