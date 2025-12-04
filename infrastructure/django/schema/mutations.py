import graphene

class DummyMutation(graphene.Mutation):
    ok = graphene.Boolean()

    def mutate(self, info):
        return DummyMutation(ok=True)

class Mutation(graphene.ObjectType):
    dummy = DummyMutation.Field()
