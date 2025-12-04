import graphene
from graphene_django.types import DjangoObjectType
from inverdata import settings
from .models import EntidadFinanciera, IndicadorFinanciero, ValorPeriodoIndicadorEntidad, UmbralIndicador
from apps.core.utils.hashids import encode_id, decode_id
from apps.core.utils.camels_report import generar_pdf_camels


class EntidadFinancieraType(DjangoObjectType):
    hashid = graphene.String()
    segmento = graphene.String()

    class Meta:
        model = EntidadFinanciera
        fields = ('nombre', 'segmento', 'estado')
    
    def resolve_hashid(parent, info):
        return encode_id(parent.id)


class IndicadorFinancieroType(DjangoObjectType):
    hashid = graphene.String()
    para_analisis = graphene.Boolean()
    
    class Meta:
        model = IndicadorFinanciero

    def resolve_hashid(self, info):
        from hashids import Hashids
        return Hashids(min_length=8, salt="8vGhZMSldCnJZqKw3Q4NHUIUjRpRiyEKVvv0aj2F6Z8").encode(self.id)
    

class IndicadorConValorType(graphene.ObjectType):
    indicador = graphene.Field(IndicadorFinancieroType)
    valor = graphene.String()
    mes = graphene.Int()
    anio = graphene.Int()

class UmbralIndicadorType(DjangoObjectType):
    
    class Meta:
        model = UmbralIndicador
        

class ValorPeriodoIndicadorEntidadType(DjangoObjectType):
    indicador = graphene.Field(IndicadorFinancieroType) 
    analisis = graphene.Field(UmbralIndicadorType) 
    para_analisis = graphene.Boolean()

    class Meta:
        model = ValorPeriodoIndicadorEntidad
    
    def resolve_analisis(self, info):
        # Obtener los umbrales asociados al indicador financiero
        umbrales = self.indicador.umbrales.all()
        valor = self.valor  # Valor del indicador en ese periodo

        # Buscar el análisis correspondiente al valor
        for umbral in umbrales:
            if umbral.limite_superior is None:  # Caso de "mayor a X%"
                if valor > umbral.limite_inferior:
                    return umbral
            elif umbral.limite_inferior <= valor <= umbral.limite_superior:
                return umbral
        
        return "Sin análisis disponible"  # Si no encuentra un umbral aplicable

class DetalleEntidadConIndicadores(graphene.ObjectType):
    entidad = graphene.Field(EntidadFinancieraType)
    indicadores = graphene.List(ValorPeriodoIndicadorEntidadType)

class CategoriaIndicadorConIndicadoresType(graphene.ObjectType):
    nombre = graphene.String()
    indicadores = graphene.List(IndicadorConValorType)

class Query(graphene.ObjectType):
    todas_las_entidades = graphene.List(EntidadFinancieraType)
    entidad = graphene.Field(
        EntidadFinancieraType,
        hashid=graphene.String(required=True)
    )

    detalle_entidad = graphene.Field(
        DetalleEntidadConIndicadores,
        hashid=graphene.String(required=True),
        mes=graphene.Int(required=True),
        anio=graphene.Int(required=True),
    )

    
    todos_los_indicadores = graphene.List(
        IndicadorFinancieroType, 
        para_analisis=graphene.Boolean(required=True)
    )
    
    valores_por_entidad = graphene.List(
        ValorPeriodoIndicadorEntidadType,
        entidad_id=graphene.Int(required=True),
        mes=graphene.Int(required=False),
        anio=graphene.Int(required=False),
        para_analisis=graphene.Boolean(required=False)
    )

    #query {
    #    entidadFinanciera(hashid: "B9n3pWkzqL") {
    #        nombre
    #        segmento
    #        estado
    #        hashid
    #    }
    #}

    def resolve_entidad(root, info, hashid):
        id_real = decode_id(hashid)
        return EntidadFinanciera.objects.get(id=id_real)

    #query {
    #    todasLasEntidades {
    #        id
    #        nombre
    #        segmento
    #        estado
    #    }
    #}
    def resolve_todas_las_entidades(self, info, **kwargs):
        return EntidadFinanciera.objects.all()

    def resolve_todos_los_indicadores(self, info, para_analisis, **kwargs):
        if para_analisis:
            return IndicadorFinanciero.objects.filter(para_analisis=True)
        else:
            return IndicadorFinanciero.objects.all()


    def resolve_valores_por_entidad(self, info, entidad_id, mes=None, anio=None, para_analisis=False, **kwargs):
        if mes and anio:
            if para_analisis:
                return ValorPeriodoIndicadorEntidad.objects.filter(
                    entidad__id=entidad_id,
                    indicador__para_analisis=para_analisis,
                    mes=mes,
                    anio=anio
                )
            else:
                return ValorPeriodoIndicadorEntidad.objects.filter(
                    entidad__id=entidad_id,
                    mes=mes,
                    anio=anio
                )
        else:
            return ValorPeriodoIndicadorEntidad.objects.filter(entidad__id=entidad_id)
        
    
    def resolve_detalle_entidad(self, info, hashid, mes, anio):
        from hashids import Hashids
        from django.conf import settings

        hashids = Hashids(salt=settings.HASHID_SALT, min_length=16)
        try:
            decoded = hashids.decode(hashid)
            entidad_id = decoded[0]
        except Exception:
            return None

        entidad = EntidadFinanciera.objects.get(id=entidad_id)
        indicadores = ValorPeriodoIndicadorEntidad.objects.filter(
            entidad_id=entidad_id,
            indicador__para_analisis=True,
            mes=mes,
            anio=anio
        )

        return DetalleEntidadConIndicadores(entidad=entidad, indicadores=indicadores)
    

    indicadores_por_categoria = graphene.List(
        CategoriaIndicadorConIndicadoresType,
        hashid=graphene.String(required=True),
        mes=graphene.Int(required=True),
        anio=graphene.Int(required=True)
    )

    #query {
    #    indicadoresPorCategoria(hashid: "KLkNGyA7wA6Q3Wv5", mes: 2, anio: 2025) {
    #        nombre
    #        indicadores {
    #        indicador {
    #            hashid
    #            nombre
    #            codigo
    #        }
    #        valor
    #        mes
    #        anio
    #        }
    #    }
    #}

    def resolve_indicadores_por_categoria(self, info, hashid, mes, anio):
        entidad_id = decode_id(hashid)
        if not entidad_id:
            raise Exception("Hashid inválido")
        try:
            entidad = EntidadFinanciera.objects.get(pk=entidad_id)
        except EntidadFinanciera.DoesNotExist:
            return []

        valores = (
            ValorPeriodoIndicadorEntidad.objects
            .filter(entidad=entidad, mes=mes, anio=anio)
            .select_related("indicador__categoria")
            .order_by("indicador__categoria__id", "indicador__codigo")
        )

        categorias_dict = {}
        for valor in valores:
            categoria = valor.indicador.categoria
            cat_id = categoria.id

            if cat_id not in categorias_dict:
                categorias_dict[cat_id] = {
                    "nombre": categoria.nombre,
                    "indicadores": []
                }

            categorias_dict[cat_id]["indicadores"].append(
                IndicadorConValorType( 
                    indicador=valor.indicador,
                    valor=valor.valor,
                    mes=valor.mes,
                    anio=valor.anio
                )
            )

        resultado = []
        for cat_id in sorted(categorias_dict.keys()):
            cat_data = categorias_dict[cat_id]
            resultado.append(CategoriaIndicadorConIndicadoresType(
                nombre=cat_data["nombre"],
                indicadores=cat_data["indicadores"]
            ))

        return resultado



class CrearEntidadFinanciera(graphene.Mutation):
    class Arguments:
        nombre = graphene.String(required=True)
        segmento = graphene.String(required=True)
        calificacion_riesgo = graphene.String(required=True)
        estado = graphene.String(required=True)

    entidad = graphene.Field(EntidadFinancieraType)

    def mutate(self, info, nombre, segmento, calificacion_riesgo, estado):
        entidad = EntidadFinanciera(
            nombre=nombre,
            segmento=segmento,
            calificacion_riesgo=calificacion_riesgo,
            estado=estado
        )
        entidad.save()
        return CrearEntidadFinanciera(entidad=entidad)


class GenerarPDFCAMELS(graphene.Mutation):
    class Arguments:
        entidad_id = graphene.ID(required=True)
        mes = graphene.Int(required=True)
        anio = graphene.Int(required=True)

    url_pdf = graphene.String()

    def mutate(self, info, entidad_id, mes, anio):
        entidad_id = decode_id(entidad_id)
        entidad = EntidadFinanciera.objects.get(pk=entidad_id)
        
        # mutation {
        #    GenerarPDF(entidadId: "1", mes: 2, anio: 2025) {
        #        urlPdf
        #    }
        # }
        # Aquí generas el PDF en disco temporal (o en media/)
        filename = generar_pdf_camels(entidad, mes, anio)
        
        request = info.context
        scheme = request.scheme
        host = request.get_host()
        full_url = f"{scheme}://{host}{settings.MEDIA_URL}pdf/{filename}"

        return GenerarPDFCAMELS(url_pdf=full_url)


class Mutation(graphene.ObjectType):
    crear_entidad = CrearEntidadFinanciera.Field()
    generar_pdf_camels = GenerarPDFCAMELS.Field()



schema = graphene.Schema(query=Query, mutation=Mutation)
