# Contexto atualizado — Behavioral UX Analytics

**MBA em Data Science & AI — TripleTen | Sprint 19 — Projeto Final**  
**Fonte:** REES46 — eCommerce Behavior Data from Multi-Category Store  
**Status:** auditoria e comparação de outubro/novembro concluídas; desenho da análise restrita às sessões com carrinho  
**Atualização:** 14 de dezembro de 2026

## 1. Projeto e pergunta

O projeto estuda padrões comportamentais de navegação e sua associação com conversão em e-commerce. A base é observacional, anonimizada e não contém informações demográficas, cliques em elementos de interface, erros de formulário, latência, disponibilidade de estoque ou avaliações explícitas de usabilidade.

**Pergunta revisada para o recorte administrável:**

> Nas sessões que adicionaram ao carrinho, quais padrões de exploração anteriores à primeira adição estão associados a uma compra posterior na mesma sessão, e quais perfis comportamentais aparecem entre os usuários que chegaram ao carrinho?

O escopo atual concentra a análise em sessões com pelo menos um evento `cart`. Sessões sem carrinho ficam fora da coorte. Portanto, os resultados não representam todos os visitantes nem permitem comparar a coorte que adicionou ao carrinho com a que nunca adicionou.

## 2. Objetivos adaptados

1. Reconstruir em ordem temporal as jornadas das sessões com carrinho, preservando todos os eventos dessas sessões, inclusive os anteriores ao primeiro carrinho.
2. Comparar a exploração pré-carrinho — visualizações, produtos e categorias — entre sessões com e sem compra posterior.
3. Medir conversão pós-carrinho no grão de sessão e tratar eventos `purchase` como linhas de item, não como pedidos.
4. Criar perfis de usuários que chegaram ao carrinho, agregando as suas sessões com carrinho; os perfis não cobrem usuários sem carrinho.
5. Prever compra posterior ao primeiro carrinho usando somente variáveis disponíveis até esse momento.
6. Interpretar resultados como associações e formular hipóteses de UX sobre descoberta de produtos e progressão até compra.
7. Documentar que remoções de carrinho não podem ser medidas diretamente nos arquivos de outubro e novembro.

## 3. Dados e processamento

Os arquivos mensais completos usados são outubro e novembro de 2019. Cada linha representa um evento com os campos `event_time`, `event_type`, `product_id`, `category_id`, `category_code`, `brand`, `price`, `user_id` e `user_session`.

| Mês | Eventos | Tamanho do CSV extraído | Tipos encontrados |
|---|---:|---:|---|
| Outubro de 2019 | 42.448.764 | 5.668.612.855 bytes | `view`, `cart`, `purchase` |
| Novembro de 2019 | 67.501.979 | 9.006.762.395 bytes | `view`, `cart`, `purchase` |

DuckDB é usado para ler e agregar os CSVs em disco sob limite de memória configurável. Pandas pode ser usado depois da redução/agregação; não carregar os cerca de 110 milhões de eventos brutos simultaneamente em RAM. Parquet é o formato de intercâmbio recomendado para as tabelas agregadas.

Não fazer amostragem aleatória de linhas: isso fragmentaria as sessões. Se o volume exigir amostra para ML, selecionar sessões completas ou usuários completos e registrar critério, proporção e limitações.

## 4. Regra de compra, sessão e target

- A base não tem `order_id`; não é possível identificar pedidos reais nem inferir quantidade comprada.
- `purchase` representa um evento/linha de item. Remover apenas duplicatas de compra exatamente iguais nos nove campos; preservar registros do mesmo produto com outros horários ou campos diferentes.
- Unidade primária da conversão: sessão com ao menos um `cart`.
- O horário do primeiro `cart` é o marco da target.
- Target 1: existe ao menos uma linha `purchase` estritamente posterior ao primeiro `cart`, na mesma sessão.
- Target 0: não há compra posterior observada na mesma sessão. Uma compra anterior ao carrinho não conta como conversão pós-carrinho.
- Compra e primeiro carrinho no mesmo timestamp, sem compra posterior, seria ambígua e ficaria fora da target binária. Nenhum empate desse tipo foi observado nos dois arquivos auditados.
- Uma compra em sessão posterior não é atribuída ao carrinho anterior; “sem compra posterior na sessão” não significa que o usuário nunca comprou.

Para previsão no momento do primeiro carrinho, features devem ser limitadas a informações já observáveis até então. Não usar contagens de sessão completa, compras, duração final ou outros eventos posteriores como preditores. Isso evita vazamento do futuro.

## 5. Resultados da auditoria e comparação

| Indicador | Outubro | Novembro |
|---|---:|---:|
| Eventos `view` | 40.779.399 | 63.556.110 |
| Eventos `cart` | 926.516 | 3.028.930 |
| Eventos `purchase` | 742.849 | 916.939 |
| Sessões com carrinho | 573.097 | 1.743.342 |
| Usuários com carrinho no mês | 337.117 | 826.315 |
| Sessões com compra após o primeiro carrinho | 290.229 | 647.319 |
| Sessões sem compra posterior ao carrinho | 282.868 | 1.096.023 |
| Sessões com ordem temporal ambígua | 0 | 0 |
| Taxa de compra pós-carrinho | **50,64%** | **37,13%** |
| Linhas de `purchase` após deduplicação exata | 742.773 | 916.930 |
| Linhas de compra removidas como duplicatas exatas | 76 | 9 |
| Eventos `remove_from_cart` no arquivo completo | **0** | **0** |
| Eventos `remove_from_cart` nas sessões com carrinho | **0** | **0** |

A taxa caiu 13,51 pontos percentuais em novembro. Novembro tem aproximadamente 3,04 vezes mais sessões com carrinho, mas a taxa de conversão é menor. As taxas também foram menores em novembro em cada faixa observada de visualizações pré-carrinho:

| Visualizações antes do carrinho | Outubro | Novembro |
|---|---:|---:|
| 0 | 48,70% | 42,02% |
| 1 | 54,62% | 41,40% |
| 2–3 | 48,43% | 35,65% |
| 4–7 | 45,70% | 32,50% |
| 8+ | 44,23% | 30,73% |

Com os dois meses juntos, a taxa ponderada é 937.548 / 2.316.439 = 40,47%. Ela não deve ser apresentada sozinha, pois esconde a diferença mensal. É razoável usar os dois meses para aumentar volume, mantendo o mês explícito, métricas mensais e uma validação temporal. Avaliar treino em outubro e teste em novembro; verificar sobreposição de usuários e evitar vazamento entre sessões do mesmo usuário.

`remove_from_cart` não aparece em nenhum dos arquivos. A ausência não comprova que o evento inexista em outros meses ou versões do dataset. Não inferir remoção, abandono causal ou fricção a partir de sessões sem compra posterior.

## 6. Bases analíticas

### Sessão com carrinho

Uma linha por combinação de mês e sessão (`month`, `user_session`), apenas para sessões com ao menos um carrinho. Preservar todos os eventos da sessão para calcular:

- `user_id` e número de IDs associados à sessão;
- início/fim da sessão e primeiro horário de carrinho;
- contagens gerais de eventos e medidas de produtos/categorias;
- visualizações, produtos e categorias antes do primeiro carrinho;
- linhas de compra anteriores, empatadas ou posteriores ao primeiro carrinho;
- target `conversion_after_first_cart`.

A tabela comparativa consolidada é `cart_session_features_both`. `user_session` deve ser interpretado junto a `month`, pois a chave segura da tabela é mês + sessão.

### Usuário com carrinho

Uma linha por usuário que aparece na coorte de sessões com carrinho. Agregar as sessões por `user_id`; manter o ID apenas como chave, nunca como feature. Features recomendadas para segmentação incluem médias/medianas de exploração pré-carrinho, diversidade de produtos/categorias e proporções de sessões em faixas de exploração. Volume de sessões é informação de suporte e pode dominar clusters se usado sem transformação.

Não incluir taxa de conversão nem eventos posteriores como entradas do clustering comportamental. Manter outcomes em tabela separada e usá-los para descrever os clusters após o ajuste. Excluir ou investigar sessões associadas a mais de um `user_id` antes da agregação: foram observadas 5 em outubro e 29 em novembro.

## 7. Ferramentas e organização

- Processamento dos CSVs completos e agregações: DuckDB com limite de memória e temporários em disco.
- Análise/modelagem em pandas: após agregação, usando Parquet e somente as colunas necessárias à pergunta.
- Unidade da análise de conversão/modelo: sessão com carrinho.
- Unidade do clustering: usuário com pelo menos uma sessão com carrinho.
- Ao agrupar meses, preservar coluna `month`; sempre publicar resultados separados por mês além do agregado.
- Dados observacionais sustentam associações e hipóteses, não conclusões causais de UX.

Os notebooks do processo são `behavioral_ux_analytics.ipynb` e `behavioral_ux_oct_nov_comparison.ipynb`. Os resultados comparativos executados ficam em `behavioral_ux_oct_nov_outputs/`, incluindo `monthly_comparison.csv` e `exploration_by_month_and_conversion.csv`.

## 8. Limitações e pendências

1. Nenhum evento explícito de remoção está presente em outubro ou novembro.
2. Não existe ID de pedido; a unidade observável é evento de item e sessão.
3. A target é compra posterior na mesma sessão, não conversão futura em qualquer sessão.
4. Não generalizar os resultados para sessões sem carrinho nem para outros meses sem nova auditoria.
5. A contagem de marcas ausentes em outubro variou entre leitores CSV: 6.113.008 no DuckDB e 6.117.080 na auditoria pandas anterior. Padronizar a interpretação de sentinelas de nulo antes de publicar métricas de missingness.
6. Atribuições de sessão com mais de um `user_id` precisam ser resolvidas/excluídas na base por usuário.
7. Relatar diferenças mensais; o agregado de 40,47% esconde a queda de 13,51 pontos percentuais em novembro.
8. Arquivos brutos, bancos DuckDB, temporários e Parquet grandes devem permanecer fora do Git; versionar código, notebooks, documentação e relatórios leves.
