import csv
import io
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, Response
from banco import db
from modelo import Produto, Movimentacao
from IA import analisar_produtos

app = Flask(__name__)
app.secret_key = 'chave_secreta_trabalho'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///estoque.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    busca = request.args.get('busca', '')
    filtro_status = request.args.get('status', 'todos')
    
    query = Produto.query
    if busca:
        query = query.filter(
            (Produto.nome.contains(busca)) | 
            (Produto.codigo.contains(busca)) |
            (Produto.categoria.contains(busca))
        )
        
    produtos = query.all()
    produtos_analisados = analisar_produtos(produtos)

    # Filtros rápidos dos botões
    if filtro_status == 'repor':
        produtos_analisados = [item for item in produtos_analisados if item['dados'].precisa_repor()]
    elif filtro_status == 'vencendo':
        produtos_analisados = [item for item in produtos_analisados if item['alerta_validade'] is not None]
    elif filtro_status == 'classe_a':
        produtos_analisados = [item for item in produtos_analisados if item['classe_abc'] == 'A']

    # Indicadores gerais do painel
    todos_produtos = Produto.query.all()
    analise_geral = analisar_produtos(todos_produtos)
    
    total_itens = sum(p.qtd_atual for p in todos_produtos)
    valor_estoque = sum(p.qtd_atual * p.preco_custo for p in todos_produtos)
    lucro_total = sum(p.total_vendido * (p.preco_venda - p.preco_custo) for p in todos_produtos)
    qtd_alertas = sum(1 for p in todos_produtos if p.precisa_repor())

    # Dados para os gráficos
    qtd_abc = [
        sum(1 for item in analise_geral if item['classe_abc'] == 'A'),
        sum(1 for item in analise_geral if item['classe_abc'] == 'B'),
        sum(1 for item in analise_geral if item['classe_abc'] == 'C')
    ]
    top_5 = analise_geral[:5]
    nomes_top = [item['dados'].nome for item in top_5]
    valores_top = [round(item['faturamento'], 2) for item in top_5]

    return render_template(
        'index.html',
        produtos=produtos_analisados,
        total_itens=total_itens,
        valor_estoque=valor_estoque,
        lucro_total=lucro_total,
        qtd_alertas=qtd_alertas,
        busca=busca,
        filtro_status=filtro_status,
        qtd_abc=qtd_abc,
        nomes_top=nomes_top,
        valores_top=valores_top
    )

@app.route('/novo', methods=['GET', 'POST'])
def novo_produto():
    if request.method == 'POST':
        codigo_digitado = request.form['codigo'].upper().strip()
        
        # Evita erro caso tente cadastrar um código SKU repetido
        if Produto.query.filter_by(codigo=codigo_digitado).first():
            flash(f'O código {codigo_digitado} já está cadastrado!', 'erro')
            return redirect(url_for('novo_produto'))

        data_val_str = request.form.get('validade')
        data_val = datetime.strptime(data_val_str, '%Y-%m-%d').date() if data_val_str else None
        qtd_inicial = int(request.form['qtd_atual'])

        novo = Produto(
            codigo=codigo_digitado,
            nome=request.form['nome'],
            categoria=request.form['categoria'],
            qtd_atual=qtd_inicial,
            qtd_minima=int(request.form['qtd_minima']),
            preco_custo=float(request.form['preco_custo']),
            preco_venda=float(request.form['preco_venda']),
            validade=data_val
        )
        db.session.add(novo)
        db.session.flush()

        if qtd_inicial > 0:
            mov = Movimentacao(
                produto_id=novo.id,
                tipo='ENTRADA',
                quantidade=qtd_inicial,
                motivo='Estoque inicial no cadastro'
            )
            db.session.add(mov)

        db.session.commit()
        flash('Produto cadastrado com sucesso!', 'sucesso')
        return redirect(url_for('index'))
        
    return render_template('produtos.html', produto=None)

@app.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar_produto(id):
    prod = Produto.query.get_or_404(id)
    
    if request.method == 'POST':
        data_val_str = request.form.get('validade')
        prod.codigo = request.form['codigo'].upper().strip()
        prod.nome = request.form['nome']
        prod.categoria = request.form['categoria']
        prod.qtd_minima = int(request.form['qtd_minima'])
        prod.preco_custo = float(request.form['preco_custo'])
        prod.preco_venda = float(request.form['preco_venda'])
        prod.validade = datetime.strptime(data_val_str, '%Y-%m-%d').date() if data_val_str else None
        
        db.session.commit()
        flash('Dados do produto atualizados!', 'sucesso')
        return redirect(url_for('index'))
        
    return render_template('produtos.html', produto=prod)

@app.route('/movimentar/<int:id>', methods=['POST'])
def movimentar_estoque(id):
    prod = Produto.query.get_or_404(id)
    tipo = request.form['tipo']
    qtd = int(request.form['quantidade'])
    motivo = request.form.get('motivo', '').strip()

    if qtd <= 0:
        flash('A quantidade deve ser maior que zero.', 'erro')
        return redirect(url_for('index'))

    if tipo == 'ENTRADA':
        prod.qtd_atual += qtd
        texto_motivo = motivo if motivo else 'Reposição de estoque'
        flash(f'Entrada de +{qtd} un. em {prod.nome} registrada!', 'sucesso')
    elif tipo == 'SAIDA':
        if prod.qtd_atual < qtd:
            flash(f'Estoque insuficiente! Disponível: {prod.qtd_atual} un.', 'erro')
            return redirect(url_for('index'))
        prod.qtd_atual -= qtd
        prod.total_vendido += qtd
        texto_motivo = motivo if motivo else 'Venda / Saída manual'
        flash(f'Saída de -{qtd} un. em {prod.nome} registrada!', 'sucesso')

    nova_mov = Movimentacao(
        produto_id=prod.id,
        tipo=tipo,
        quantidade=qtd,
        motivo=texto_motivo
    )
    db.session.add(nova_mov)
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/historico')
def historico():
    tipo_filtro = request.args.get('tipo', 'TODOS')
    query = Movimentacao.query
    
    if tipo_filtro in ['ENTRADA', 'SAIDA']:
        query = query.filter_by(tipo=tipo_filtro)
        
    movimentacoes = query.order_by(Movimentacao.data_hora.desc()).all()
    return render_template('historico.html', movimentacoes=movimentacoes, tipo_filtro=tipo_filtro)

@app.route('/exportar')
def exportar_csv():
    produtos = Produto.query.all()
    analisados = analisar_produtos(produtos)

    saida = io.StringIO()
    # Adiciona BOM para o Excel abrir acentos corretamente
    saida.write('\ufeff')
    escritor = csv.writer(saida, delimiter=';')
    
    escritor.writerow([
        'Codigo SKU', 'Produto', 'Categoria', 'Curva ABC', 
        'Estoque Atual', 'Estoque Minimo', 'Preco Custo', 
        'Preco Venda', 'Total Vendido', 'Faturamento (R$)', 
        'Lucro Gerado (R$)', 'Status IA', 'Sugestao Compra'
    ])

    for item in analisados:
        p = item['dados']
        escritor.writerow([
            p.codigo, p.nome, p.categoria, f"Classe {item['classe_abc']}",
            p.qtd_atual, p.qtd_minima, f"{p.preco_custo:.2f}",
            f"{p.preco_venda:.2f}", p.total_vendido, f"{item['faturamento']:.2f}",
            f"{item['lucro_gerado']:.2f}", item['prioridade'], item['sugestao_compra']
        ])

    return Response(
        saida.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=relatorio_inteligente_estoque.csv'}
    )

@app.route('/popular')
def popular_demonstracao():
    if Produto.query.count() > 0:
        flash('O banco já possui produtos cadastrados!', 'erro')
        return redirect(url_for('index'))

    hoje = date.today()
    exemplos = [
        Produto(codigo='INF-001', nome='Notebook Dell Inspiron', categoria='Informática', qtd_atual=4, qtd_minima=5, preco_custo=2800.0, preco_venda=3650.0, total_vendido=18),
        Produto(codigo='PER-002', nome='Mouse Sem Fio Logitech', categoria='Periféricos', qtd_atual=25, qtd_minima=10, preco_custo=55.0, preco_venda=119.90, total_vendido=65),
        Produto(codigo='PER-003', nome='Teclado Mecânico RGB', categoria='Periféricos', qtd_atual=0, qtd_minima=6, preco_custo=140.0, preco_venda=269.90, total_vendido=32),
        Produto(codigo='MON-004', nome='Monitor LG 24" IPS', categoria='Monitores', qtd_atual=8, qtd_minima=4, preco_custo=620.0, preco_venda=899.00, total_vendido=14),
        Produto(codigo='ALI-005', nome='Café Gourmet 500g', categoria='Copa / Alimentos', qtd_atual=12, qtd_minima=8, preco_custo=18.0, preco_venda=32.00, total_vendido=40, validade=hoje + timedelta(days=7)),
        Produto(codigo='ALI-006', nome='Leite Integral 1L', categoria='Copa / Alimentos', qtd_atual=6, qtd_minima=10, preco_custo=4.20, preco_venda=6.50, total_vendido=55, validade=hoje + timedelta(days=3)),
        Produto(codigo='CAB-007', nome='Cabo HDMI 2.0 2m', categoria='Acessórios', qtd_atual=40, qtd_minima=15, preco_custo=12.0, preco_venda=29.90, total_vendido=22),
        Produto(codigo='IMP-008', nome='Toner Impressora Laser', categoria='Suprimentos', qtd_atual=3, qtd_minima=5, preco_custo=85.0, preco_venda=165.00, total_vendido=9)
    ]

    db.session.add_all(exemplos)
    db.session.flush()

    for p in exemplos:
        db.session.add(Movimentacao(produto_id=p.id, tipo='ENTRADA', quantidade=p.qtd_atual + p.total_vendido, motivo='Carga inicial de demonstração'))
        if p.total_vendido > 0:
            db.session.add(Movimentacao(produto_id=p.id, tipo='SAIDA', quantidade=p.total_vendido, motivo='Histórico de vendas acumuladas'))

    db.session.commit()
    flash('8 produtos de demonstração carregados com sucesso!', 'sucesso')
    return redirect(url_for('index'))

@app.route('/excluir/<int:id>')
def excluir_produto(id):
    prod = Produto.query.get_or_404(id)
    db.session.delete(prod)
    db.session.commit()
    flash('Produto e seu histórico foram removidos.', 'sucesso')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)