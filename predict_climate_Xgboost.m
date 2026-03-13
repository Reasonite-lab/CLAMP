function df_out = predict_climate_Xgboost(X)
     % 确保环境
    if count(py.sys.path,pwd) == 0 
    insert(py.sys.path,int32(0),pwd);
    end

    X = py.numpy.array(X);  
    
    % 预测结果
    results = py.Xgboost_climate_predictor11.predict(X);
    df_out = double(results);  
  
end
