# Dicionário de dados dos Parquets

Este documento descreve `session_features_both.parquet` e `user_cluster_features.parquet`, gerados pelo notebook de comparação outubro–novembro. Os tipos abaixo refletem os arquivos Parquet lidos atualmente com pandas; os inteiros são contagens/identificadores e as datas usam fuso UTC.

## `session_features_both.parquet`

Uma linha por sessão com pelo menos um evento `cart`, para outubro ou novembro de 2019. A chave esperada é a combinação `month` + `user_session`. A tabela mantém sessões com mais de um `user_id` associado; use `user_ids_in_session == 1` para análises por usuário sem atribuição ambígua. Eventos `purchase` são deduplicados exatamente nos nove campos originais para os campos de contagem `purchase_lines_*`; `raw_purchase_events` preserva a contagem sem deduplicação.

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `month` | string | Mês de origem dos eventos, no formato `YYYY-MM` (`2019-10` ou `2019-11`). |
| `user_session` | string | Identificador da sessão no dataset de origem. |
| `user_id` | inteiro | Identificador do usuário associado à sessão. É o menor `user_id` encontrado na sessão; quando houver mais de um, a atribuição é ambígua e `user_ids_in_session` será maior que 1. |
| `user_ids_in_session` | inteiro | Quantidade de `user_id` distintos observados na sessão. |
| `session_start` | datetime UTC | Horário do primeiro evento registrado na sessão. |
| `session_end` | datetime UTC | Horário do último evento registrado na sessão. |
| `first_cart_time` | datetime UTC | Horário do primeiro evento `cart` da sessão. |
| `event_count` | inteiro | Número total de eventos registrados na sessão, incluindo todos os tipos. |
| `view_events` | inteiro | Número de eventos `view` na sessão. |
| `cart_events` | inteiro | Número de eventos `cart` na sessão. É pelo menos 1 nesta tabela. |
| `remove_events` | inteiro | Número de eventos `remove_from_cart` na sessão. |
| `raw_purchase_events` | inteiro | Número original de eventos `purchase` na sessão, antes da deduplicação de linhas idênticas. |
| `distinct_products` | inteiro | Número de `product_id` distintos observados em todos os eventos da sessão. Valores nulos não contam. |
| `distinct_categories` | inteiro | Número de `category_id` distintos observados em todos os eventos da sessão. Valores nulos não contam. |
| `distinct_brands` | inteiro | Número de marcas distintas observadas em todos os eventos da sessão. Valores nulos não contam. |
| `views_before_cart` | inteiro | Número de eventos `view` com timestamp estritamente anterior a `first_cart_time`. |
| `products_viewed_before_cart` | inteiro | Número de produtos distintos vistos antes do primeiro carrinho. |
| `categories_viewed_before_cart` | inteiro | Número de categorias distintas vistas antes do primeiro carrinho. |
| `purchase_lines_after_cart` | inteiro | Número de linhas `purchase` deduplicadas exatamente, com timestamp estritamente posterior ao primeiro carrinho. |
| `purchase_lines_tied_with_cart` | inteiro | Número de linhas `purchase` deduplicadas exatamente, com timestamp igual ao primeiro carrinho. |
| `purchase_lines_before_cart` | inteiro | Número de linhas `purchase` deduplicadas exatamente, com timestamp anterior ao primeiro carrinho. |
| `conversion_after_first_cart` | inteiro anulável | Rótulo de conversão pós-carrinho: `1` se houver compra posterior; `0` se não houver compra posterior nem empate de timestamp; nulo se houver compra empatada com o primeiro carrinho e nenhuma posterior. |

## `user_cluster_features.parquet`

Uma linha por usuário com sessões com carrinho. A tabela agrega as sessões de outubro e novembro e foi preparada para segmentação: os atributos descrevem volume e exploração **antes do primeiro carrinho**. Não contém a taxa de conversão, que deve ser analisada separadamente. Só entram sessões com `user_id` não nulo e `user_ids_in_session == 1`; assim, sessões com associação ambígua de usuário são excluídas desta agregação.

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `user_id` | inteiro | Identificador do usuário; chave de uma linha nesta tabela. |
| `cart_sessions` | inteiro | Total de sessões com carrinho atribuídas ao usuário nos dois meses. |
| `cart_sessions_oct` | inteiro | Número dessas sessões em outubro de 2019. |
| `cart_sessions_nov` | inteiro | Número dessas sessões em novembro de 2019. |
| `avg_views_before_cart` | decimal | Média de eventos `view` anteriores ao primeiro carrinho, calculada entre as sessões com carrinho do usuário. |
| `median_views_before_cart` | decimal | Mediana de eventos `view` anteriores ao primeiro carrinho, entre as sessões do usuário. |
| `avg_products_before_cart` | decimal | Média de produtos distintos vistos antes do primeiro carrinho por sessão. |
| `avg_categories_before_cart` | decimal | Média de categorias distintas vistas antes do primeiro carrinho por sessão. |
| `share_sessions_zero_views_before_cart` | decimal | Proporção das sessões do usuário com zero eventos `view` antes do primeiro carrinho. |
| `share_sessions_four_plus_views_before_cart` | decimal | Proporção das sessões do usuário com pelo menos 4 eventos `view` antes do primeiro carrinho. |
| `share_sessions_eight_plus_views_before_cart` | decimal | Proporção das sessões do usuário com pelo menos 8 eventos `view` antes do primeiro carrinho. |
| `avg_minutes_until_first_cart` | decimal | Média de minutos entre `session_start` e `first_cart_time`, calculada entre as sessões do usuário. |

As três colunas `share_sessions_*` são proporções entre `0` e `1` (por exemplo, `0.25` equivale a 25%), não percentuais entre 0 e 100. Médias e medianas podem ser fracionárias. Todas as sessões consideradas nas agregações têm pelo menos um carrinho.

## Interpretação e limites

- `purchase` representa uma linha de evento/item; o dataset não fornece `order_id`, portanto essas colunas não devem ser interpretadas como número de pedidos.
- A compra só conta como conversão pós-carrinho se for estritamente posterior ao primeiro `cart` na mesma sessão. Empates sem compra posterior permanecem sem rótulo binário.
- Sessão com carrinho sem compra posterior observada não indica, por si só, abandono, remoção do carrinho ou fricção causal.
- A agregação por usuário cobre apenas usuários com sessões elegíveis nos dois arquivos usados; não representa necessariamente toda a atividade desses usuários fora da coorte com carrinho.
