from openai import OpenAI
from config_data import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)

models = client.models.list()

for model in models.data:
    print(model.id)