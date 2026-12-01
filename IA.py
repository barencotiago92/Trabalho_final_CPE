from datetime import datetime

def analisar_produtos(lista_produtos):
    faturamento_geral = sum(p.total_vendido * p.preco_venda for p in lista_produtos)
    
    produtos_ordenados = sorted(
        lista_produtos, 
        key=lambda p: p.total_vendido * p.preco_venda, 
        reverse=True
    )

    acumulado = 0
    resultado = []

    for prod in produtos_ordenados:
        fat_produto = prod.total_vendido * prod.preco_venda
        lucro_produto = prod.total_vendido * (prod.preco_venda - prod.preco_custo)
        acumulado += fat_produto
        
        # 1. Classificação Curva ABC
        if faturamento_geral == 0:
            classe = 'C'
        else:
            porcentagem = (acumulado / faturamento_geral) * 100
            if porcentagem <= 80:
                classe = 'A'
            elif porcentagem <= 95:
                classe = 'B'
            else:
                classe = 'C'

        # 2. Previsão de Ruptura (Em quantos dias o estoque acaba)
        previsao_dias = None
        if prod.total_vendido > 0 and prod.qtd_atual > 0:
            # Estima uma média diária considerando um ciclo de 30 dias
            media_diaria = prod.total_vendido / 30.0
            if media_diaria > 0:
                previsao_dias = int(prod.qtd_atual / media_diaria)

        # 3. Inteligência de Reposição e Prioridade
        sugestao = 0
        prioridade = 'Normal'
        
        if prod.qtd_atual == 0:
            prioridade = 'Crítica'
            sugestao = prod.qtd_minima * 2
        elif prod.precisa_repor():
            prioridade = 'Atenção'
            sugestao = (prod.qtd_minima * 2) - prod.qtd_atual

        # 4. Verificação de Validade (Alerta até 15 dias)
        dias_venc = prod.dias_para_vencer()
        alerta_validade = None
        if dias_venc is not None:
            if dias_venc < 0:
                alerta_validade = 'Vencido'
            elif dias_venc <= 15:
                alerta_validade = f'Vence em {dias_venc}d'

        resultado.append({
            'dados': prod,
            'faturamento': fat_produto,
            'lucro_gerado': lucro_produto,
            'classe_abc': classe,
            'prioridade': prioridade,
            'sugestao_compra': sugestao,
            'alerta_validade': alerta_validade,
            'previsao_dias': previsao_dias
        })

    return resultado