# Fleet Force Calculator 2.0

Aplicação de terminal em Python para registrar, consultar e comparar custos operacionais de frotas. O projeto integra a Sprint 2 do Challenge FIAP × Sem Parar Empresas e evolui a calculadora da Sprint 1 com persistência local, histórico e CRUD completo, mantendo os cálculos financeiros originais.

## Objetivos da Sprint 2

- Persistir análises mensais em JSON e recuperá-las após reiniciar a aplicação.
- Cadastrar, listar, consultar, atualizar e excluir análises.
- Comparar dois períodos distintos da mesma frota.
- Centralizar validações e proteger o arquivo existente contra falhas de escrita.
- Corrigir indicadores cujo denominador seja zero, conforme o feedback da Sprint 1.

## Requisitos e execução

- Python 3.10 ou superior.
- Somente a biblioteca padrão do Python.
- Terminal com suporte a UTF-8 recomendado.

Em uma cópia limpa do repositório, não é necessário instalar pacotes:

```bash
python main.py
```

Se o sistema usar o comando `python3`:

```bash
python3 main.py
```

Na primeira execução, a aplicação cria `data/analyses.json` com histórico vazio. Esse arquivo de execução é ignorado pelo Git.

## Menu e fluxo de uso

```text
=======================================================
          FLEET FORCE | CALCULADORA DE FROTAS
                      VERSÃO 2.0
=======================================================

[1] Cadastrar nova análise
[2] Listar histórico de análises
[3] Consultar análise detalhada
[4] Atualizar análise
[5] Excluir análise
[6] Comparar períodos
[0] Encerrar aplicação
```

No cadastro, informe nome da frota, período em `MM/AAAA`, quantidade de veículos, distância, litros consumidos e todas as seis categorias de custo. Números decimais aceitam vírgula ou ponto, sem símbolo de moeda.

- **Create:** valida os dados de origem e todos os indicadores derivados, impede frota/período duplicados, grava o registro e só então mostra o relatório.
- **Read:** lista o histórico por frota e período ou abre uma análise completa por seleção numérica.
- **Update:** mostra os valores atuais; Enter mantém cada valor. ID e data de criação são preservados.
- **Delete:** mostra o registro e exige a confirmação literal `EXCLUIR`.
- **Cancelar:** seleções aceitam `0`; cadastro e edição também podem ser cancelados digitando `0` no nome da frota.

As opções numéricas exibidas no terminal são apenas atalhos visuais. As operações internas usam UUIDs imutáveis.

Mensagens de feedback usam prefixos consistentes: `[CRIADO]`, `[ATUALIZADO]` e `[EXCLUÍDO]` confirmam operações já persistidas; `[ERRO]` indica falhas de validação, cálculo ou armazenamento; `[AVISO]` informa limitações não fatais; `[INFO]` comunica o encerramento ou contexto geral; e `[CANCELADO]` confirma que a operação não alterou dados. Esses prefixos não aparecem nas linhas dos relatórios nem nos indicadores financeiros.

## Comparação histórica

A comparação exige ao menos dois meses distintos da mesma identidade normalizada de frota. A ordem escolhida não importa: o sistema determina automaticamente o período anterior e o atual, inclusive quando os meses não são consecutivos.

São comparados custo total, custo por veículo, custo por quilômetro, as seis categorias, quantidade de veículos, distância, consumo médio e custo de combustível por quilômetro. Cada linha apresenta valores anterior e atual, variação absoluta, variação percentual e tendência: `Aumentou`, `Diminuiu`, `Estável` ou `Não comparável`.

Quando a base anterior é zero, a porcentagem é exibida como `Indisponível (base zero)`, mas a tendência ainda é determinada pelos valores. Quando um indicador não existe em algum período, a porcentagem mostra `Indisponível (indicador não disponível)` e nenhuma variação é fabricada.

A tolerância absoluta de `0,005` é aplicada somente à classificação da tendência, para evitar que valores apresentados como iguais em duas casas decimais recebam tendências contraditórias. A variação absoluta e a percentual sempre usam a diferença matemática original, sem substituí-la por zero e sem arredondamento intermediário. Aumento de custo não é rotulado automaticamente como ineficiência, e redução não é apresentada como economia comprovada.

## Indicadores e fórmulas

```text
Custo total = soma das seis categorias
Custo por veículo = custo total / veículos
Custo por km = custo total / distância
Distribuição = custo da categoria / custo total × 100
Consumo médio = distância / litros
Custo de combustível por km = combustível / distância
Variação absoluta = atual - anterior
Variação percentual = (atual - anterior) / anterior × 100
```

Os cálculos não arredondam etapas intermediárias. Relatórios usam duas casas decimais e padrão brasileiro (`R$ 1.234,56`). Valores agregados e derivados precisam permanecer finitos. Overflow numérico, conversões fora do limite e resultados não finitos são rejeitados antes da persistência.

### Zero, indisponível e inválido

Esses estados são intencionalmente diferentes:

- custo zero com distância positiva produz um indicador válido de `R$ 0,00/km`;
- distância zero torna custo por km e combustível por km indisponíveis: `Indisponível (0 km informado)`;
- zero litro torna o consumo médio indisponível: `Indisponível (0 litro informado)`;
- custo total zero torna a distribuição percentual indisponível;
- valores negativos, booleanos, `NaN` e infinitos são inválidos e rejeitados.

Essa regra resolve o feedback da Sprint 1: a versão anterior mostrava incorretamente `R$ 0,00/km` quando não havia distância informada.

## Modelo de dados e persistência

O arquivo `data/analyses.json` contém apenas dados de origem; indicadores são recalculados ao consultar, atualizar ou comparar. Estrutura resumida:

```json
{
  "schema_version": 1,
  "analyses": [
    {
      "id": "8e4dd749-c4f5-4bc4-8f1c-4a66954d61d2",
      "fleet_name": "Frota Comercial",
      "period": "2026-10",
      "vehicle_count": 40,
      "distance_km": 85000.0,
      "fuel_consumption_liters": 9500.0,
      "costs": {
        "fuel": 54000.0,
        "maintenance": 18000.0,
        "tolls": 12000.0,
        "fines": 3000.0,
        "taxes": 8000.0,
        "other": 2000.0
      },
      "created_at": "2026-11-27T05:00:00Z",
      "updated_at": "2026-11-27T05:00:00Z"
    }
  ]
}
```

### Escrita atômica

Cada alteração valida os dados de origem e indicadores derivados, carrega e valida o histórico atual, aplica a mudança em memória, valida o resultado, grava um temporário UTF-8 na mesma pasta, executa `flush` e `fsync` e finalmente troca o destino com `os.replace()`. Temporários são removidos após falhas. Arquivos corrompidos, ilegíveis, com indicadores não finitos ou com versão incompatível são preservados e bloqueiam modificações inseguras; a aplicação não os substitui por uma coleção vazia.

A persistência JSON foi projetada para execução local por um único usuário. Ela não garante modificações concorrentes seguras entre múltiplos processos.

## Validação e erros

- Nome de frota obrigatório; espaços são compactados. Correspondência ignora caixa, acentos e diferenças de espaçamento, mas o nome de exibição é preservado.
- Período mensal real em `MM/AAAA`, persistido como `AAAA-MM`.
- Quantidade de veículos inteira e estritamente positiva.
- Distância, litros e valores monetários finitos e não negativos.
- Conversões numéricas, agregações e indicadores derivados sem overflow e com resultado finito.
- Todas e somente as categorias combustível, manutenção, pedágios, multas, impostos e outros.
- UUID válido e único, timestamps com fuso e combinação frota/período única.
- Estrutura raiz e `schema_version` exatamente compatíveis.

Erros esperados usam exceções de domínio (`ValidationError`, `AnalysisNotFoundError`, `DuplicateAnalysisError`, `StorageError` e `CorruptedStorageError`) e são exibidos sem traceback. `Ctrl+C` e fim de entrada encerram a aplicação de forma controlada.

## Estrutura

```text
fleet-force-calculator/
├── main.py                    # inicialização e tratamento de encerramento
├── src/
│   ├── calculations.py        # cálculos determinísticos da Sprint 1
│   ├── validation.py          # regras compartilhadas de validação
│   ├── storage.py             # leitura e escrita JSON atômica
│   ├── analysis_service.py    # CRUD e regras de negócio
│   ├── comparison.py          # variações e tendências históricas
│   ├── input.py               # coleta interativa
│   ├── report.py              # relatórios e formatação brasileira
│   ├── menu.py                # navegação e orquestração
│   └── exceptions.py          # exceções de domínio
├── data/.gitkeep              # diretório vazio versionado
└── tests/                     # testes unittest isolados
```

## Testes automatizados

Execute a suíte completa a partir da raiz:

```bash
python -m unittest discover -s tests -v
```

Os testes usam `tempfile.TemporaryDirectory`, não acessam `data/analyses.json` e cobrem cálculos, overflow, validação pré-persistência, persistência e falhas, CRUD, recuperação após reinício, comparação, mensagens da CLI, relatórios, menu e fluxos integrados.

## Evolução desde a Sprint 1

- Mantidos e reutilizados os cálculos de custo total, média por veículo, custo por km, distribuição, maior categoria, consumo e combustível por km.
- Corrigida a semântica de divisão por zero apontada pelo professor.
- Adicionados nome de frota normalizado, UUID, período normalizado e timestamps UTC.
- Substituído o fluxo repetitivo por menu persistente com CRUD e comparação.
- Adicionadas validação central, exceções de domínio e persistência atômica.
- Corrigida a codificação dos textos em português.

## Limitações e roadmap

- Uso local e individual; não há coordenação de concorrência entre processos.
- Entrada manual, sem importação de planilhas, API, autenticação ou interface gráfica.
- Não há diagnóstico automático de eficiência, benchmark externo ou recomendação operacional.
- Valores monetários usam `float` por simplicidade acadêmica; a apresentação e as tendências aplicam precisão consistente, mas o projeto não é um sistema contábil.

Como evolução futura, a separação entre regras de negócio e persistência permite migrar o armazenamento local para uma solução relacional como SQLite, sem que isso seja uma funcionalidade atual.
