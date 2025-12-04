import re
import pandas as pd
from decimal import Decimal
from decimal import ROUND_HALF_UP
from django import forms
from django.contrib import admin
from django.shortcuts import render, redirect
from django.urls import path
from django.contrib import messages
from django.utils.html import format_html
from django.urls import reverse
from .models import (EntidadFinanciera, 
                     IndicadorFinanciero, 
                     ValorPeriodoIndicadorEntidad, 
                     ValorPeriodoIndicador,
                     CategoriaIndicador, 
                     UmbralIndicador, 
                     MetodoAnalisis,
                     CategoriaMetodoAnalisis,
                     MetodoAnalisisIndicador,
                     CoberturaCosede,
                     PesoIndicadorAnual, 
                     PesoMetodoRiesgo,  
                     SituacionIndicadorPeriodo,
                     FirmaCalificadora,
                     CalificacionEntidad
                    )





def normalizar_nombre(nombre):
    """Convierte el nombre a una forma estándar para comparación."""
    nombre = nombre.upper().strip()
    nombre = re.sub(r'\b(LTDA|LIMITADA)\b', '', nombre)  # eliminar LTDA o LIMITADA
    nombre = re.sub(r'\s+', ' ', nombre)  # eliminar espacios múltiples
    return nombre.strip()

def recalcular_sc_sa_indicadores(anio_actual: int, mes_actual: int):
    """
    Calcula y actualiza el SC (situación crítica) y SA (situación adecuada)
    de cada indicador usado en CAMELS, basándose en los históricos de 48 meses anteriores
    a un mes y año dado (excluyendo el mes actual).
    """

    # Obtenemos todos los indicadores que tienen configuración de CAMELS
    indicadores_camels = MetodoAnalisisIndicador.objects.all()

    for indicador_metodo in indicadores_camels:
        indicador = indicador_metodo.indicador
        
        # Obtener históricos de 48 meses anteriores
        historicos = ValorPeriodoIndicadorEntidad.objects.filter(indicador=indicador).exclude(mes=mes_actual, anio=anio_actual).order_by('-anio', '-mes')[:48]
    
        if historicos.count() < 12:
            print(f"⚠️ Pocos datos para indicador {indicador.nombre}. Solo {historicos.count()} registros.")
            continue  # Saltamos si no hay datos suficientes
        
        valores = [h.valor for h in historicos]

        # Calcular media y desviación estándar
        media = sum(valores) / Decimal(len(valores))
        varianza = sum([(v - media) ** 2 for v in valores]) / Decimal(len(valores))
        desviacion_estandar = varianza.sqrt()

        # Calcular SC y SA
        sc = media - (Decimal("1.5") * desviacion_estandar)
        sa = media + (Decimal("1.5") * desviacion_estandar)

        # Actualizar los valores
        indicador_metodo.situacion_critica = round(sc, 5)
        indicador_metodo.situacion_adecuada = round(sa, 5)
        indicador_metodo.save()

        print(f"✅ SC y SA actualizados para {indicador.nombre}: SC={sc}, SA={sa}")

class CargarExcelForm(forms.Form):
    archivo = forms.FileField()
    #usar_fechas_excel = forms.BooleanField(required=False, label="Usar fechas desde el archivo Excel")
    #anio = forms.IntegerField(required=False)
    #mes = forms.IntegerField(required=False)

    #def clean(self):
        #cleaned_data = super().clean()
        #usar_fechas_excel = cleaned_data.get("usar_fechas_excel")
        #anio = cleaned_data.get("anio")
        #mes = cleaned_data.get("mes")

        #if not usar_fechas_excel and (anio is None or mes is None):
        #    raise forms.ValidationError("Debe proporcionar mes y año si no usa fechas desde el Excel.")



@admin.register(EntidadFinanciera)
class EntidadFinancieraAdmin(admin.ModelAdmin):
    list_display = ('id', 'ruc', 'nombre', 'segmento', 'estado', 'mostrar_logo','creado_en', 'actualizado_en')
    list_filter = ('estado', 'segmento')
    search_fields = ('nombre', 'segmento', 'ruc')
    ordering = ('nombre',)

    def mostrar_logo(self, obj):
        if obj.logo:
            return format_html('<img src="{}" width="50" height="50" style="object-fit:contain;" />', obj.logo.url)
        return "Sin logo"

    mostrar_logo.short_description = "Logo"



@admin.register(CategoriaMetodoAnalisis)
class CategoriaMetodoAnalisisAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'nombre_corto', 'metodo', 'peso', 'creado_en', 'actualizado_en')

@admin.register(MetodoAnalisisIndicador)
class MetodoAnalisisIndicador(admin.ModelAdmin):
    list_display = ('id', 'metodo', 'indicador', 'categoria', 'codigo','ponderacion','creado_en', 'actualizado_en')
    list_filter = ('categoria', 'metodo')


@admin.register(CategoriaIndicador)
class CategoriaIndicadorAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'estado', 'creado_en', 'actualizado_en')
    list_filter = ('estado', 'nombre')
    search_fields = ('estado', 'nombre')
    ordering = ('nombre',)

@admin.register(IndicadorFinanciero)
class IndicadorFinancieroAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'codigo', 'formula', 'categoria', 'estado', 'para_analisis', 'creado_en', 'actualizado_en')
    list_filter = ('estado', 'para_analisis', 'categoria')
    search_fields = ('nombre', 'codigo', 'formula')
    ordering = ('nombre',)

@admin.register(ValorPeriodoIndicadorEntidad)
class ValorPeriodoIndicadorEntidadAdmin(admin.ModelAdmin):
    list_display = ('id', 'entidad', 'indicador', 'valor', 'mes', 'anio', 'creado_en', 'actualizado_en')
    list_filter = ('anio', 'mes', 'entidad', 'indicador')
    search_fields = ('entidad__nombre', 'indicador__nombre')
    ordering = ('-anio', '-mes')

    # Método para definir URLs personalizadas dentro del Admin
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('cargar-excel/', self.admin_site.admin_view(self.cargar_excel), name='cargar_excel'),
        ]
        return custom_urls + urls
    
    def cargar_excel_old(self, request):
        if request.method == "POST":
            form = CargarExcelForm(request.POST, request.FILES)
            if form.is_valid():
                usar_fechas_excel = form.cleaned_data["usar_fechas_excel"]
                anio_form = form.cleaned_data.get("anio")
                mes_form = form.cleaned_data.get("mes")
                excel_file = request.FILES["archivo"]

                df = pd.read_excel(excel_file, header=None)  # Leer sin encabezado

                # Cargar entidades e indicadores
                entidades = {e.nombre.strip(): e for e in EntidadFinanciera.objects.all()}
                indicadores_por_nombre = {i.nombre.strip(): i for i in IndicadorFinanciero.objects.all()}
                indicadores_por_formula = {
                    i.formula.strip(): i for i in IndicadorFinanciero.objects.exclude(formula__isnull=True).exclude(formula="")
                }

                registros_creados = 0
                fecha_actual = None  # Se usará para mantener la última fecha válida

                print(">>>>>>>df.shape[1]: " + str(df.shape[1]))
                for col_index in range(1, df.shape[1]):  # Desde columna B en adelante
                    if usar_fechas_excel:
                        # Verificar y actualizar fecha de corte si existe
                        raw_fecha = df.iloc[0, col_index]
                        if not pd.isna(raw_fecha):
                            try:
                                fecha_actual = pd.to_datetime(raw_fecha)
                            except Exception as e:
                                print(f"[WARN] Fecha inválida '{raw_fecha}' en columna {col_index}: {e}")
                                continue

                        if fecha_actual is None:
                            print(f"[ERROR] No hay fecha válida para columna {col_index}, y no hay una anterior definida.")
                            continue

                        anio = fecha_actual.year
                        mes = fecha_actual.month

                    else:
                        anio = anio_form
                        mes = mes_form

                    # Nombre de la cooperativa en fila 1
                    nombre_entidad = str(df.iloc[1, col_index]).strip()
                    print("Entidad: " + nombre_entidad + " mes: " + str(mes) + " anio: " + str(anio))
                    if not nombre_entidad or nombre_entidad.startswith("Unnamed"):
                        continue

                    entidad = entidades.get(nombre_entidad)
                    if not entidad:
                        print(f"[ERROR] Entidad no registrada: '{nombre_entidad}'")
                        continue

                    # Procesar indicadores desde la fila 3 (índice 3)
                    for fila_index in range(3, df.shape[0]):
                        nombre_indicador = str(df.iloc[fila_index, 0]).strip()
                        valor = df.iloc[fila_index, col_index]

                        if not nombre_indicador or pd.isna(valor):
                            continue

                        indicador = indicadores_por_nombre.get(nombre_indicador) or indicadores_por_formula.get(nombre_indicador)
                        if not indicador:
                            print(f"[WARN] Indicador no encontrado: '{nombre_indicador}' para entidad '{nombre_entidad}'")
                            continue

                        try:
                            valor_indice = Decimal(valor * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                        except Exception as e:
                            print(f"[ERROR] Valor inválido '{valor}' para indicador '{nombre_indicador}': {e}")
                            continue
                        
                        
                        print ("["+str(registros_creados)+"] Indicador: " + nombre_indicador + ": " + str(valor_indice))
                        obj, creado = ValorPeriodoIndicadorEntidad.objects.update_or_create(
                            entidad=entidad,
                            indicador=indicador,
                            anio=anio,
                            mes=mes,
                            defaults={"valor": valor_indice}
                        )
                        registros_creados += 1

                self.message_user(request, f"Se han registrado {registros_creados} valores correctamente.", messages.SUCCESS)
                return render(request, "admin/cargar_excel.html", {"form": form})
                #return redirect("..")
        else:
            form = CargarExcelForm()

        return render(request, "admin/cargar_excel.html", {"form": form})


    # Vista para renderizar la página de carga de Excel
    def cargar_excelbackup(self, request):
        """Vista para manejar la carga del archivo Excel."""
        if request.method == "POST":
            form = CargarExcelForm(request.POST, request.FILES)
            if form.is_valid():
                anio = form.cleaned_data["anio"]
                mes = form.cleaned_data["mes"]
                excel_file = request.FILES["archivo"]
                # usar_fechas_excel = form.cleaned_data["usar_fechas_excel"]

                df = pd.read_excel(excel_file, header=0)  # Cargar el archivo

                # Verificar si el Excel tiene el formato correcto
                if df.shape[1] < 2:
                    self.message_user(request, "El archivo Excel no tiene suficientes columnas.", messages.ERROR)
                    return render(request, "admin/cargar_excel.html", {"form": form})

                # Extraer entidades financieras de la base de datos
                entidades = {e.nombre: e for e in EntidadFinanciera.objects.all()}
                # Extraer indicadores en dos diccionarios (nombre y fórmula)
                indicadores_por_nombre = {i.nombre.strip(): i for i in IndicadorFinanciero.objects.all()}
                indicadores_por_formula = {i.formula.strip(): i for i in IndicadorFinanciero.objects.exclude(formula__isnull=True).exclude(formula="")}

                registros_creados = 0
                # Avanzar columna por columna (Entidad Financiera)
                ind = 0
                for col in df.columns[1:]:  # Ignorar la primera columna que es el nombre del indicador
                    nombre_entidad = col.strip()
                    
                    if nombre_entidad not in entidades:
                        print("X Entidad No registrada: " + nombre_entidad + " mes: " + str(mes) + " anio: " +str(anio) )
                        continue  # Saltar si la entidad financiera no está registrada

                    entidad = entidades[nombre_entidad]

                    # Leer todos los valores de la columna (indicadores para esa entidad)
                    # print("Entidad: "  + nombre_entidad)
                    j=0
                    for i, valor in enumerate(df[col]):
                        nombre_indicador = df.iloc[i, 0].strip()  # Primera columna contiene los nombres de los indicadores
                        
                        # Buscar primero por nombre y luego por fórmula
                        valor_indice_vacio = pd.isna(valor)
                        if not valor_indice_vacio:
                            j+=1
                            indicador = indicadores_por_nombre.get(nombre_indicador) or indicadores_por_formula.get(nombre_indicador)
                            if indicador:
                                valor_indice = Decimal(valor * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                                #valor_indice = Decimal(valor)
                                # Verificar si ya existe el registro
                                obj, creado = ValorPeriodoIndicadorEntidad.objects.update_or_create(
                                    entidad=entidad,
                                    indicador=indicador,
                                    anio=anio,
                                    mes=mes,
                                    defaults={"valor": valor_indice}
                                )
                                registros_creados += 1
                                #print ("[" + str(registros_creados) + "]:  Entidad: " + entidad.nombre + " i: "+ str(ind) + " indicador: " + indicador.nombre + " valor: " + f"{valor_indice}%")
                            else:
                                print("i: " + str(j) + " " + nombre_indicador + " fail")

                self.message_user(request, f"Se han registrado {registros_creados} valores correctamente.", messages.SUCCESS)
                return render(request, "admin/cargar_excel.html", {"form": form})
        else:
            form = CargarExcelForm()

        return render(request, "admin/cargar_excel.html", {"form": form})

    
    def cargar_excel(self, request):
        if request.method == "POST":
            form = CargarExcelForm(request.POST, request.FILES)
            if form.is_valid():
                excel_file = request.FILES["archivo"]
                hojas = pd.read_excel(excel_file, sheet_name=None, header=None)  # <-- todas las hojas

                entidades = {normalizar_nombre(e.nombre): e for e in EntidadFinanciera.objects.all()}
                indicadores_por_nombre = {i.nombre.strip(): i for i in IndicadorFinanciero.objects.all()}
                indicadores_por_formula = {
                    i.formula.strip(): i for i in IndicadorFinanciero.objects.exclude(formula__isnull=True).exclude(formula="")
                }

                registros_creados = 0

                for nombre_hoja, df in hojas.items():
                    fechas = df.iloc[0]
                    cooperativas = df.iloc[1]
                    fecha_actual = None

                    for col in range(1, df.shape[1]):
                        celda_fecha = fechas[col]
                        if not pd.isna(celda_fecha):
                            fecha_actual = pd.to_datetime(celda_fecha)

                        if fecha_actual is None:
                            continue

                        mes = fecha_actual.month
                        anio = fecha_actual.year

                        nombre_columna = str(cooperativas[col]).strip()

                        # Validación para evitar errores con valores vacíos o NaN
                        if pd.isna(cooperativas[col]) or not nombre_columna or nombre_columna.lower() == 'nan':
                            print(f"Columna {col} ignorada: nombre de entidad vacío o inválido.")
                            continue
    
                        nombre_normalizado = normalizar_nombre(nombre_columna)

                        match_segmento = re.match(r"VT_TOTAL SEGMENTO (\d+)", nombre_columna, re.IGNORECASE)
                        if match_segmento:
                            numero_segmento = int(match_segmento.group(1))

                            for i in range(2, df.shape[0]):
                                nombre_indicador = str(df.iloc[i, 0]).strip()
                                valor = df.iloc[i, col]

                                if pd.isna(valor):
                                    continue

                                indicador = indicadores_por_nombre.get(nombre_indicador) or indicadores_por_formula.get(nombre_indicador)
                                if not indicador:
                                    print(f"> Indicador {nombre_indicador} en columna '{nombre_columna}' - No reconocido")
                                    continue

                                try:
                                    valor_indice = Decimal(valor * 100).quantize(Decimal("0.00001"), rounding=ROUND_HALF_UP)
                                    ValorPeriodoIndicador.objects.update_or_create(
                                        indicador=indicador,
                                        anio=anio,
                                        mes=mes,
                                        segmento=numero_segmento,
                                        defaults={"valor": valor_indice}
                                    )
                                    registros_creados += 1
                                except Exception as e:
                                    print(f"Error en columna '{nombre_columna}' - {nombre_indicador}: {e}")
                            continue

                        if not nombre_normalizado or nombre_normalizado not in entidades:
                            print(f"* Entidad '{nombre_normalizado}' - No reconocida")
                            continue

                        entidad = entidades[nombre_normalizado]

                        for i in range(2, df.shape[0]):
                            nombre_indicador = str(df.iloc[i, 0]).strip()
                            valor = df.iloc[i, col]

                            if pd.isna(valor):
                                continue

                            indicador = indicadores_por_nombre.get(nombre_indicador) or indicadores_por_formula.get(nombre_indicador)
                            if not indicador:
                                print(f"> Indicador {nombre_indicador} de {nombre_normalizado} - No reconocido")
                                continue

                            try:
                                valor_indice = Decimal(valor * 100).quantize(Decimal("0.00001"), rounding=ROUND_HALF_UP)
                                ValorPeriodoIndicadorEntidad.objects.update_or_create(
                                    entidad=entidad,
                                    indicador=indicador,
                                    anio=anio,
                                    mes=mes,
                                    defaults={"valor": valor_indice}
                                )
                                registros_creados += 1
                            except Exception as e:
                                print(f"Error con {nombre_normalizado} - {nombre_indicador}: {e}")

                self.message_user(request, f"Se han registrado {registros_creados} valores correctamente.", messages.SUCCESS)
                return render(request, "admin/cargar_excel.html", {"form": form})
        else:
            form = CargarExcelForm()

        return render(request, "admin/cargar_excel.html", {"form": form})


    
    # def cargar_excel_ultimo(self, request):
    #     if request.method == "POST":
    #         form = CargarExcelForm(request.POST, request.FILES)
    #         if form.is_valid():
    #             excel_file = request.FILES["archivo"]
    #             df = pd.read_excel(excel_file, header=None)

    #             fechas = df.iloc[0]
    #             cooperativas = df.iloc[1]

    #             entidades = {normalizar_nombre(e.nombre): e for e in EntidadFinanciera.objects.all()}
    #             indicadores_por_nombre = {i.nombre.strip(): i for i in IndicadorFinanciero.objects.all()}
    #             indicadores_por_formula = {i.formula.strip(): i for i in IndicadorFinanciero.objects.exclude(formula__isnull=True).exclude(formula="")}

    #             registros_creados = 0

    #             fecha_actual = None
    #             for col in range(1, df.shape[1]):
    #                 celda_fecha = fechas[col]
    #                 if not pd.isna(celda_fecha):
    #                     fecha_actual = pd.to_datetime(celda_fecha)

    #                 if fecha_actual is None:
    #                     continue  # Saltar columnas sin fecha definida

    #                 mes = fecha_actual.month
    #                 anio = fecha_actual.year

    #                 nombre_entidad = str(cooperativas[col]).strip()
    #                 nombre_entidad = normalizar_nombre(nombre_entidad)
    #                 if not nombre_entidad or nombre_entidad not in entidades:
    #                     print(f"* Entidad {nombre_entidad} - No reconocida" )
    #                     continue

    #                 entidad = entidades[nombre_entidad]

    #                 for i in range(2, df.shape[0]):
    #                     nombre_indicador = str(df.iloc[i, 0]).strip()
    #                     valor = df.iloc[i, col]

    #                     if pd.isna(valor):
    #                         continue

    #                     indicador = indicadores_por_nombre.get(nombre_indicador) or indicadores_por_formula.get(nombre_indicador)
    #                     if not indicador:
    #                         print(f"> Indicador {nombre_indicador } de {nombre_entidad} - No reconocido" )
    #                         continue

    #                     try:
    #                         valor_indice = Decimal(valor * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    #                         #print(f"Entidad {nombre_entidad} - {nombre_indicador}: {str(valor_indice)} - mes: {str(mes)}" )
    #                         obj, creado = ValorPeriodoIndicadorEntidad.objects.update_or_create(
    #                             entidad=entidad,
    #                             indicador=indicador,
    #                             anio=anio,
    #                             mes=mes,
    #                             defaults={"valor": valor_indice}
    #                         )
    #                         registros_creados += 1
    #                     except Exception as e:
    #                         print(f"Error con {nombre_entidad} - {nombre_indicador}: {e}")

    #             self.message_user(request, f"Se han registrado {registros_creados} valores correctamente.", messages.SUCCESS)
    #             return render(request, "admin/cargar_excel.html", {"form": form})
    #     else:
    #         form = CargarExcelForm()

    #     return render(request, "admin/cargar_excel.html", {"form": form})

    # Método para agregar el botón en Django Admin
    def cargar_excel_boton(self, request):
        url = reverse("admin:cargar_excel")
        return format_html('<a class="button" href="{}">📂 Cargar Excel</a>', url)

    cargar_excel_boton.short_description = "Carga de Excel"

    # Agregar el botón a la lista de acciones
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['cargar_excel_url'] = reverse("admin:cargar_excel")
        return super().changelist_view(request, extra_context=extra_context)



@admin.register(UmbralIndicador)
class UmbralIndicadorAdmin(admin.ModelAdmin):

    list_display = ('id', 'indicador', 'limite_inferior', 'limite_superior', 'calificacion', 'descripcion' ,'creado_en', 'actualizado_en')
    list_filter = ('calificacion', )
    search_fields = ('descripcion', )
    ordering = ('id',)

@admin.register(MetodoAnalisis)
class MetodoAnalisisAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'creado_en', 'actualizado_en')
    ordering = ('id',)

@admin.register(CoberturaCosede)
class CoberturaCosedeAdmin(admin.ModelAdmin):
    list_display = ('tipo_entidad', 'segmento', 'monto_cobertura')
    list_filter = ('tipo_entidad',)
    search_fields = ('tipo_entidad',)
    ordering = ('tipo_entidad', 'segmento')

@admin.register(PesoIndicadorAnual)
class PesoIndicadorAnualAdmin(admin.ModelAdmin):
    list_display = ('indicador', 'anio', 'peso')
    list_filter = ('anio',)
    search_fields = ('indicador__nombre', 'indicador__codigo')
    ordering = ('anio', 'indicador__codigo')

@admin.register(SituacionIndicadorPeriodo)
class SituacionIndicadorPeriodoAdmin(admin.ModelAdmin):
    list_display = ('indicador', 'anio', 'situacion_critica', 'situacion_adecuada')
    list_filter = ('anio', )
    search_fields = ('indicador__nombre', 'indicador__codigo')
    ordering = ('anio', 'indicador__codigo')

@admin.register(PesoMetodoRiesgo)
class PesoMetodoRiesgoAdmin(admin.ModelAdmin):
    list_display = ("metodo", "tiene_calificacion_riesgo", "peso")
    list_filter = ("tiene_calificacion_riesgo", "metodo")
    search_fields = ("metodo__nombre",)

@admin.register(FirmaCalificadora)
class FirmaCalificadoraAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'creado_en', 'actualizado_en')
    search_fields = ('nombre',)
    ordering = ('nombre',)


@admin.register(CalificacionEntidad)
class CalificacionEntidadAdmin(admin.ModelAdmin):
    list_display = (
        'entidad',
        'firma',
        'fecha_corte',
        'calificacion_riesgo',
        'actualizado_en',
    )
    list_filter = (
        'firma',
        'calificacion_riesgo',
    )
    search_fields = (
        'entidad__nombre',
        'firma__nombre',
        'calificacion_riesgo__nombre',
    )
    ordering = ('-fecha_corte',)
    date_hierarchy = 'fecha_corte'    