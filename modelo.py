from datetime import datetime, date
from banco import db

class Produto(db.Model):
    __tablename__ = 'produtos'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(50), unique=True, nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    categoria = db.Column(db.String(50), nullable=False)
    qtd_atual = db.Column(db.Integer, default=0)
    qtd_minima = db.Column(db.Integer, default=5)
    preco_custo = db.Column(db.Float, nullable=False)
    preco_venda = db.Column(db.Float, nullable=False)
    validade = db.Column(db.Date, nullable=True)
    total_vendido = db.Column(db.Integer, default=0)
    
    # Relacionamento: um produto tem várias movimentações
    movimentacoes = db.relationship('Movimentacao', backref='produto', cascade='all, delete-orphan', lazy=True)

    # Calcula quanto % de lucro o produto dá por venda
    def margem_lucro(self):
        if self.preco_venda <= 0:
            return 0
        return ((self.preco_venda - self.preco_custo) / self.preco_venda) * 100

    # Verifica se está no ponto de reposição
    def precisa_repor(self):
        return self.qtd_atual <= self.qtd_minima

    # Calcula quantos dias faltam para vencer
    def dias_para_vencer(self):
        if not self.validade:
            return None
        return (self.validade - date.today()).days


class Movimentacao(db.Model):
    __tablename__ = 'movimentacoes'
    
    id = db.Column(db.Integer, primary_key=True)
    produto_id = db.Column(db.Integer, db.ForeignKey('produtos.id'), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # 'ENTRADA' ou 'SAIDA'
    quantidade = db.Column(db.Integer, nullable=False)
    motivo = db.Column(db.String(120), nullable=True)