from datetime import date
from django.db import models
from dateutil.relativedelta import relativedelta 

# 1. LISTA GLOBAL: Movemos para cá para que Subcategoria e Despesa usem a mesma fonte.
# (Aproveitei para remover a duplicidade de 'TRANSPORTE' que existia antes).
LISTA_CATEGORIAS = [
    ('MERCADO', 'Mercado'),
    ('ALIMENTACAO', 'Alimentação'),
    ('TRANSPORTE', 'Transporte'),
    ('COMBUSTIVEL', 'Combustível'),
    ('EDUCACAO', 'Educação'),
    ('SAUDE', 'Saúde'),
    ('MORADIA', 'Moradia'),
    ('LAZER', 'Lazer'),
    ('UTILIDADES_LAR', 'Utilidades do lar'),
    ('VESTUARIO', 'Vestuário'),
    ('OUTROS', 'Outros'),
]

# --- MODELO CLIENTE ---
class Cliente(models.Model):
    nome = models.CharField(max_length=100)
    email = models.EmailField()
    telefone = models.CharField(max_length=15)

    def __str__(self):
        return self.nome

# --- NOVO MODELO: SUBCATEGORIA ---
class Subcategoria(models.Model):
    nome = models.CharField(max_length=100)
    # Vincula a subcategoria à categoria pai correspondente
    categoria_pai = models.CharField(max_length=20, choices=LISTA_CATEGORIAS)

    def __str__(self):
        # get_categoria_pai_display() exibe o nome legível (ex: "Mercado") ao invés da sigla
        return f"{self.nome} ({self.get_categoria_pai_display()})"


# --- MODELO DESPESA ---
class Despesa(models.Model):
    # A Despesa consome a lista global declarada no topo do arquivo
    CATEGORIAS = LISTA_CATEGORIAS 

    MEIOS_PAGAMENTO = [
        ('NUBANK', 'Nubank'),
        ('ELO', 'Elo'),
        ('PORTO', 'Porto'),
        ('BOLETO', 'Boleto'),
    ]

    descricao = models.CharField(max_length=200)
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    data = models.DateField(verbose_name="Data da Compra")
    
    data_vencimento = models.DateField(verbose_name="Vencimento", null=True, blank=True)
    parcelas = models.PositiveIntegerField(default=1, verbose_name="Qtd de Parcelas")
    
    categoria = models.CharField(max_length=20, choices=CATEGORIAS, default='OUTROS')
    
    # NOVO CAMPO: Liga a despesa à subcategoria.
    # on_delete=models.SET_NULL garante que se você apagar a subcategoria "Frios",
    # as despesas antigas não são apagadas, elas apenas ficam com este campo vazio (null).
    subcategoria = models.ForeignKey(
        Subcategoria, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name="Subcategoria"
    )
    
    meio_pagamento = models.CharField(max_length=10, choices=MEIOS_PAGAMENTO, default='NUBANK')

    # =========================================================
    #                    A MÁGICA DO SAVE
    # =========================================================
    def save(self, *args, **kwargs):
        # Verifica se é um registro novo (se ainda não tem ID no banco)
        is_new = self.pk is None 
        
        # Calcula o vencimento inicial das faturas
        if is_new and not self.data_vencimento:
            if self.meio_pagamento == 'NUBANK':
                meses_a_somar = 2 if self.data.day >= 30 else 1
                dia_vencimento = 10
            elif self.meio_pagamento == 'ELO':
                meses_a_somar = 2 if self.data.day >= 25 else 1
                dia_vencimento = 5
            elif self.meio_pagamento == 'PORTO':
                meses_a_somar = 2 if self.data.day >= 20 else 1
                dia_vencimento = 1
            else:
                self.data_vencimento = self.data
                meses_a_somar = 0
            
            if meses_a_somar > 0:
                novo_mes = self.data.month + meses_a_somar
                novo_ano = self.data.year
                while novo_mes > 12:
                    novo_mes -= 12
                    novo_ano += 1
                self.data_vencimento = date(novo_ano, novo_mes, dia_vencimento)

        # Guarda a descrição original para parcelamento
        descricao_original = self.descricao

        # Divide o valor na primeira parcela e ajusta o nome
        if is_new and self.parcelas > 1:
            self.valor = self.valor / self.parcelas
            self.descricao = f"{descricao_original} (1/{self.parcelas})"

        # ---------------------------------------------------------
        # CATRACA: Salva o registro atual (a 1ª parcela) no banco
        super().save(*args, **kwargs)
        # ---------------------------------------------------------

        # Gera as parcelas seguintes automaticamente
        if is_new and self.parcelas > 1:
            for i in range(2, self.parcelas + 1):
                proximo_vencimento = self.data_vencimento + relativedelta(months=i-1)
                
                Despesa.objects.create(
                    descricao=f"{descricao_original} ({i}/{self.parcelas})",
                    valor=self.valor,
                    data=self.data,
                    data_vencimento=proximo_vencimento,
                    categoria=self.categoria,
                    subcategoria=self.subcategoria, # <-- Garante que a subcategoria seja copiada para a parcela 2, 3, etc.
                    meio_pagamento=self.meio_pagamento,
                    parcelas=1 
                )
    # =========================================================

    def __str__(self):
        return f"{self.descricao} ({self.meio_pagamento}) - R$ {self.valor}"