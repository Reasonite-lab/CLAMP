def predict (X) :
    import lightgbm as lgb
    import pandas as pd
    import numpy as np
    # 确保是 2D float64 陣列
    # 将列表转换为 NumPy 数组
    # 确保输入是 2D float64 陣列
    X_new = np.atleast_2d(np.asarray(X, dtype=np.float64))
    plant_features = [
        "Lobed", "No_Teeth", "Teeth_Regul", "Teeth_Close", "Teeth_Round", "Teeth_Acute", "Teeth_Compo",
        "Nanophyl", "Leptophyl", "Leptophyl_2", "Microphyl_1", "Microphyl_2", "Microphyl_3",
        "Mesophyl_1", "Mesophyl_2", "Mesophyl_3",
        "Apex_Emargi", "Apex_Round", "Apex_Acute", "Apex_Attenu",
        "Base_Cordat", "Base_Round", "Base_Acute",
        "L_W_1_1", "L_W_1_2_1", "L_W_2_3_1", "L_W_3_4_1", "L_W_4_1",
        "Obovate", "Elliptic", "Ovate"
    ]
 
    # 创建 DataFrame，将 plant_features 作为列名，X 作为数据
    # X_new = pd.DataFrame([X], columns=plant_features)

    climate_targets = [
        "MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP",
        "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"
    ]

    # 存储所有预测结果
    predictions = pd.DataFrame()
    for target in climate_targets:
        model_file = f"C:/Users/dingl/Desktop/fossils_proxy/树模型（CV）/model/LightGBM_{target}_model.txt"
        print(f"加载模型 {target} 从{model_file}...")

        # 从文件加载模型
        model = lgb.Booster(model_file=model_file)

        # 预测
        y_pred_new = model.predict(X_new)

        predictions[target] = y_pred_new
        print(f" {target} 预测完成")
        df = pd.DataFrame(predictions)

        # 将 DataFrame 转换为 NumPy 数组
        numpy_array = df.to_numpy()
        # 保存预测结果
    return numpy_array