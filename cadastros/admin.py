from django.contrib import admin
from .models import Cliente, Despesa, Subcategoria

admin.site.site_url = "/dashboard/"
admin.site.site_header = "Controle de Auditoria e Despesas"
admin.site.site_title = "Portal de Gestão"
admin.site.index_title = "Cadastros e Lançamentos"

admin.site.register(Cliente)
admin.site.register(Despesa)
admin.site.register(Subcategoria)