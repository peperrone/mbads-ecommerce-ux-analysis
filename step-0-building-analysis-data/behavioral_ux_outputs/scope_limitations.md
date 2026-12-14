# Definições e limitações — Behavioral UX Analytics

## Regra de compra

Sem order_id, eventos purchase são linhas de item. Conversão é definida por sessão com compra posterior ao primeiro cart; não contar sessões convertidas como pedidos. Duplicatas exatas de compra nos nove campos são removidas para métricas de linhas.

## Ordem temporal

Compra estritamente posterior ao primeiro cart = conversão pós-carrinho. Empate sem compra posterior é ambíguo e fica fora do rótulo binário. A análise considera a mesma sessão.

## remove_from_cart

Nenhum evento remove_from_cart foi encontrado no arquivo completo de outubro de 2019. Não é possível medir remoções diretamente neste recorte. Sessões com carrinho sem compra posterior significam somente ausência de compra posterior observada na mesma sessão; não inferir remoção, abandono causal ou fricção específica. A ausência em outubro não prova ausência em todos os meses do dataset.
