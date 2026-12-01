# Sistema Inteligente de Gestão de Produtos e Curva ABC

**Autor:** Tiago Barenco  
**Disciplina:** Computação para Engenharia (CPE) — Turma A (2º Semestre de 2026)  
**Professora:** Claudia Abbas  

---

## 2.1 Descrição do Projeto

Este sistema resolve a dificuldade de pequenas empresas e estoques em priorizar compras e identificar produtos críticos com maior impacto financeiro. 

* **O que recebe:** Dados de produtos cadastrados via formulário web (código, nome, categoria, quantidade atual, quantidade mínima, preço de custo, preço de venda, validade e total vendido).
* **O que processa:** Armazena os registros em banco de dados relacional (SQLite), calcula o faturamento individual e acumulado, classifica automaticamente os itens na **Curva ABC** (Classe A: até 80% do faturamento; Classe B: 80% a 95%; Classe C: acima de 95%) e analisa rupturas de estoque por meio de um módulo de inteligência de regras (`IA.py`).
* **O que apresenta:** Um painel web interativo com tabela ordenada por impacto financeiro, alertas visuais de estoque mínimo, gráfico dinâmico de faturamento e recomendações prioritárias de reposição.

---

## 2.2 Requisitos de Instalação

* **Linguagem:** Python 3.11 ou superior (testado em Python 3.12).
* **Ferramentas necessárias:** Git (para clonagem do repositório) e navegador web moderno (Chrome, Edge ou Firefox).
* **Bibliotecas Python externas:** `Flask` e `Flask-SQLAlchemy` (listadas com suas versões no arquivo `requirements.txt`).
* **Sistemas operacionais testados:** Windows 10/11 (compatível também com Linux e macOS).

### Estrutura de Pastas e Arquivos Principais
```text
Trabalho_final_CPE/
├── app.py                # Arquivo principal (servidor web Flask e rotas da aplicação)
├── modelo.py             # Definição do modelo de dados SQLAlchemy (tabela Produto)
├── IA.py                 # Algoritmo de classificação Curva ABC e recomendações de estoque
├── requirements.txt      # Dependências externas com versões fixadas
├── .gitignore            # Regras para ignorar ambiente virtual, cache e banco local
└── templates/
    └── produtos.html     # Interface web HTML/CSS e gráfico Chart.js