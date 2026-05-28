import json
from datetime import date
from django.shortcuts import render
from django.db.models import Sum
from .models import Despesa, Subcategoria, LISTA_CATEGORIAS

# ==========================================
# 1. VIEW DO DASHBOARD PRINCIPAL
# ==========================================
def dashboard(request):
    base_query = Despesa.objects.all()
    periodo = request.GET.get('periodo')
    categoria_filtro = request.GET.get('categoria')
    mes_referencia = None 

    if periodo:
        try:
            ano, mes = periodo.split('-')
            base_query = base_query.filter(data_vencimento__year=ano, data_vencimento__month=mes)
            mes_referencia = date(int(ano), int(mes), 1)
        except ValueError:
            pass

    if categoria_filtro:
        base_query = base_query.filter(categoria=categoria_filtro)

    total_geral = base_query.aggregate(Sum('valor'))['valor__sum'] or 0
    quantidade_despesas = base_query.count()
    
    resumo_categorias = base_query.values('categoria').annotate(total=Sum('valor')).order_by('-total')
    resumo_pagamentos = base_query.values('meio_pagamento').annotate(total=Sum('valor')).order_by('-total')
    
    categorias_dict = dict(Despesa.CATEGORIAS)
    pagamentos_dict = dict(Despesa.MEIOS_PAGAMENTO)
    
    dados_categorias = [{'nome': categorias_dict.get(item['categoria'], item['categoria']), 'total': item['total']} for item in resumo_categorias]
    dados_pagamentos = [{'nome': pagamentos_dict.get(item['meio_pagamento'], item['meio_pagamento']), 'total': item['total']} for item in resumo_pagamentos]

    # PREPARAÇÃO PARA OS GRÁFICOS (PRINCIPAL)
    labels_categorias = [item['nome'] for item in dados_categorias]
    valores_categorias = [float(item['total']) for item in dados_categorias]
    
    labels_pagamentos = [item['nome'] for item in dados_pagamentos]
    valores_pagamentos = [float(item['total']) for item in dados_pagamentos]

    contexto = {
        'despesas': base_query,
        'dados_categorias': dados_categorias,
        'dados_pagamentos': dados_pagamentos,
        'periodo_atual': periodo,
        'mes_referencia': mes_referencia,
        'total_geral': total_geral,
        'quantidade': quantidade_despesas,
        'categoria_atual': categoria_filtro,
        'opcoes_categorias': Despesa.CATEGORIAS,
        'labels_categorias': json.dumps(labels_categorias),
        'valores_categorias': json.dumps(valores_categorias),
        'labels_pagamentos': json.dumps(labels_pagamentos),
        'valores_pagamentos': json.dumps(valores_pagamentos),
    }

    return render(request, 'cadastros/dashboard.html', contexto)


# ==========================================
# 2. VIEW DO DASHBOARD DE SUBCATEGORIAS
# ==========================================
def dashboard_subcategorias(request):
    base_query = Despesa.objects.all()
    periodo = request.GET.get('periodo')
    categoria_filtro = request.GET.get('categoria')
    mes_referencia = None 

    if periodo:
        try:
            ano, mes = periodo.split('-')
            base_query = base_query.filter(data_vencimento__year=ano, data_vencimento__month=mes)
            mes_referencia = date(int(ano), int(mes), 1)
        except ValueError:
            pass

    if categoria_filtro:
        base_query = base_query.filter(categoria=categoria_filtro)

    # Filtra apenas as despesas que POSSUEM uma subcategoria preenchida
    despesas_com_sub = base_query.filter(subcategoria__isnull=False)

    # Agrupa por Subcategoria e Soma os Valores
    resumo_subcategorias = despesas_com_sub.values(
        'subcategoria__nome', 'categoria'
    ).annotate(total=Sum('valor')).order_by('-total')

    categorias_dict = dict(LISTA_CATEGORIAS)
    
    # Formata os dados para a lista no HTML
    dados_sub = [
        {
            'nome': item['subcategoria__nome'],
            'categoria_pai': categorias_dict.get(item['categoria'], item['categoria']),
            'total': item['total']
        }
        for item in resumo_subcategorias
    ]

    # Prepara as listas para o Gráfico (Chart.js)
    labels_grafico = [item['nome'] for item in dados_sub]
    valores_grafico = [float(item['total']) for item in dados_sub]

    contexto = {
        'dados_sub': dados_sub,
        'labels_grafico': json.dumps(labels_grafico),
        'valores_grafico': json.dumps(valores_grafico),
        'periodo_atual': periodo,
        'categoria_atual': categoria_filtro,
        'mes_referencia': mes_referencia,
        'opcoes_categorias': LISTA_CATEGORIAS,
    }

    return render(request, 'cadastros/dashboard_subcategorias.html', contexto)