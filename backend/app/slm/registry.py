
BEST_MODEL = None

def set_best_model(model_name: str):
    global BEST_MODEL
    BEST_MODEL = model_name

def get_best_model():
    return BEST_MODEL or "flan_finetuned"
