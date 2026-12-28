# mbads-ecommerce-ux-analysis

Análise de comportamento de navegação e conversão em dados de e-commerce. O projeto usa os eventos de outubro e novembro de 2019 do dataset REES46 para estruturar jornadas por sessão, comparar conversão após adicionar ao carrinho e preparar atributos comportamentais para análises posteriores.

## Dados e estruturação

Os CSVs mensais originais são grandes (aproximadamente 5,7 GB em outubro e 9 GB em novembro) e ficam em `step-0-building-analysis-data/data-exported-from-kaggle/`. Eles não são versionados. Para processá-los sem carregar tudo na memória, os notebooks usam DuckDB com limite de memória e arquivos temporários em disco.

O processo realizado foi:

1. **Auditoria de outubro:** leitura completa em blocos, conferência de schema, volume, tipos de evento, valores ausentes, timestamps, preços, sessões e duplicatas observáveis; relatório e resumo estruturado em `step-0-building-analysis-data/audit_oct_report.md` e `audit_oct_summary.json`.
2. **Ingestão e tipagem:** carregamento dos eventos mensais para tabelas DuckDB, mantendo os dados originais e criando uma camada de trabalho consultável em disco.
3. **Definição da unidade analítica:** como não há `order_id`, eventos `purchase` são tratados como linhas de item. Conversão é medida como sessão convertida, e não como quantidade de pedidos. Duplicatas exatas de compra nos nove campos são removidas apenas nas métricas de linhas.
4. **Construção das jornadas:** agregação por `user_session` em ordem temporal, com horário do primeiro carrinho, exploração anterior ao carrinho, contagens e diversidade de eventos/produtos/categorias e posição temporal das compras.
5. **Comparação mensal:** aplicação das mesmas regras a outubro e novembro, focando sessões com ao menos um `cart`, comparando cobertura, perfil de eventos, conversão pós-carrinho e disponibilidade de `remove_from_cart`.
6. **Preparação de bases analíticas:** exportação de atributos por sessão e por usuário em Parquet para análises e modelagem, separando a variável de conversão dos atributos de exploração usados no clustering.

## Outline do projeto

| Etapa | Objetivo |
| --- | --- |
| 0. Construção e auditoria dos dados | Validar arquivos, schema, qualidade e limitações antes das análises. |
| 1. Análise descritiva de jornadas | Descrever exploração, carrinho e conversão por sessão, respeitando a ordem temporal. |
| 2. Comparação outubro–novembro | Avaliar diferenças de cobertura e comportamento entre os meses com definições consistentes. |
| 3. Segmentação comportamental | Agrupar usuários por atributos de navegação anteriores ao carrinho, sem incluir o alvo de conversão como entrada. |
| 4. Interpretação e recomendações | Traduzir os achados em hipóteses de UX e oportunidades para investigação, considerando as limitações de rastreamento. |

## Como executar

Abra os notebooks na pasta `step-0-building-analysis-data/` em Jupyter e instale `duckdb` no ambiente do kernel, se necessário:

- `behavioral_ux_analytics.ipynb`: auditoria e análise detalhada de outubro.
- `behavioral_ux_oct_nov_comparison.ipynb`: comparação de outubro e novembro e exportação das bases analíticas.

Os notebooks criam bancos DuckDB, arquivos Parquet e tabelas de apoio nas pastas `behavioral_ux_outputs/` e `behavioral_ux_oct_nov_outputs/`. Esses artefatos pesados e os CSVs brutos estão no `.gitignore`; relatórios, notebooks e tabelas pequenas de resultados podem ser versionados.

## Definições e limitações atuais

- Conversão pós-carrinho exige ao menos um `purchase` estritamente depois do primeiro `cart` na mesma sessão. Empates de timestamp sem compra posterior são ambíguos e ficam fora do rótulo binário.
- O dataset não tem `order_id`; portanto, não permite inferir pedidos reais a partir das linhas `purchase`.
- Outubro não contém eventos `remove_from_cart`. A ausência nesse mês não prova ausência em novembro ou em outras versões do dataset.
- Sessões com carrinho sem compra posterior observada não devem ser interpretadas automaticamente como abandono, remoção ou fricção causal.
- Diferenças mensais podem refletir sazonalidade, campanhas ou mudança na cobertura de eventos; a comparação isolada não estabelece causalidade.

Mais detalhes sobre regras e escopo estão em `step-0-building-analysis-data/behavioral_ux_outputs/scope_limitations.md` e no relatório de auditoria de outubro.

O dicionário de dados das duas tabelas Parquet está em [`datasets/DATA_DICTIONARY.md`](datasets/DATA_DICTIONARY.md).
