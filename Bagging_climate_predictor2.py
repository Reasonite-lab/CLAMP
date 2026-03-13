# 确保输入是 2D float64 陣列
import joblib
import numpy as np
import pandas as pd

# 固定特征與目标顺序（训练时即确定）

PLANT_FEATURES = [
    "Lobed", "No_Teeth", "Teeth_Regul", "Teeth_Close", "Teeth_Round",
    "Teeth_Acute", "Teeth_Compo",
    "Nanophyl", "Leptophyl", "Leptophyl_2",
    "Microphyl_1", "Microphyl_2", "Microphyl_3",
    "Mesophyl_1", "Mesophyl_2", "Mesophyl_3",
    "Apex_Emargi", "Apex_Round", "Apex_Acute", "Apex_Attenu",
    "Base_Cordat", "Base_Round", "Base_Acute",
    "L_W_1_1", "L_W_1_2_1", "L_W_2_3_1", "L_W_3_4_1", "L_W_4_1",
    "Obovate", "Elliptic", "Ovate"
]

CLIMATE_TARGETS = [
    "MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP",
    "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"
]


# 私有：模型缓存（只加载一次）

_MODELS = None


def _load_models(model_dir="model"):
    global _MODELS
    if _MODELS is None:
        _MODELS = {}
        for target in CLIMATE_TARGETS:
            try:
                model_file = f"C:/Users/dingl/Desktop/fossils_proxy/树模型（CV）/model/Bagging_{target}_model.pkl"
                _MODELS[target] = joblib.load(model_file)
                print(f"{target} 模型加载成功")
            except FileNotFoundError:
                print(f"未找到模型文件：{model_file}")
            except Exception as e:
                print(f"加载模型 {target} 时出错: {e}")
        print(f"已加载的模型: {_MODELS.keys()}")  # 打印已加载的模型



# 对外唯一接口函数 → 返回 dict 格式
def predict(X):
    model_dir = "model"
    # 一次性预测 11 个气候变量，返回 Python dict 格式

    _load_models(model_dir)

    # 确保输入是 2D float64 陣列
    X = np.atleast_2d(np.asarray(X, dtype=np.float64))

    if X.shape[1] != len(PLANT_FEATURES):
        raise ValueError(
            f"X must have {len(PLANT_FEATURES)} columns (got {X.shape[1]})"
        )

    # 预测所有变量
    predictions = {
        target: _MODELS[target].predict(X).astype(np.float64)
        for target in CLIMATE_TARGETS
    }
    results = [value for value in predictions.values()]
    df = pd.DataFrame(predictions)

    # 将 DataFrame 转换为 NumPy 数组
    numpy_array = df.to_numpy()
    return numpy_array
