# Sistema de Controle de Gastos

Sistema mobile de controle de gastos desenvolvido com Flutter no frontend e Flask no backend.

## Funcionalidades

- Cadastro, listagem, edição e exclusão de despesas
- Cálculo automático do total mensal
- Pesquisa de despesas por nome ou categoria
- Categorias pré-definidas
- Histórico financeiro

## Tecnologias

- **Backend**: Flask (Python)
- **Banco de Dados**: SQLite
- **Frontend**: Flutter (não implementado neste repositório)

## Instalação

1. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

2. Execute o servidor:
   ```bash
   python app.py
   ```

O servidor rodará em http://127.0.0.1:5000

## Credenciais de Teste

- **Email**: admin@example.com
- **Senha**: 123456

## Endpoints da API

### Despesas

- `GET /api/despesas` - Lista todas as despesas
- `POST /api/despesas` - Cria uma nova despesa
  - Body: `{"nome": "string", "valor": float, "categoria": "string", "data": "YYYY-MM-DD"}`
- `GET /api/despesas/<id>` - Obtém uma despesa específica
- `PUT /api/despesas/<id>` - Atualiza uma despesa
- `DELETE /api/despesas/<id>` - Exclui uma despesa

### Outros

- `GET /api/despesas/total_mes` - Total de gastos do mês atual
- `GET /api/despesas/search?query=<termo>` - Pesquisa despesas por nome ou categoria

## Estrutura do Banco

```sql
CREATE TABLE despesas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    valor REAL NOT NULL,
    categoria TEXT NOT NULL,
    data DATE NOT NULL
);
```

## Regras de Negócio

- Valor da despesa não pode ser negativo
- Todos os campos são obrigatórios
- Cada despesa deve ter uma categoria
- Total mensal considera apenas despesas do mês atual

## Categorias Sugeridas

- Alimentação
- Transporte
- Saúde
- Estudos
- Lazer
