import graphene
from infrastructure.django.schema.queries import Query as FinanzasQuery
from infrastructure.django.schema.mutations import Mutation as FinanzasMutation

class Query(FinanzasQuery, graphene.ObjectType):
    pass

class Mutation(FinanzasMutation, graphene.ObjectType):
    pass

schema = graphene.Schema(query=Query, mutation=Mutation)
