function df_out = predict_climate_Bagging(X)
     % 确保环境
    if count(py.sys.path,pwd) == 0 
    insert(py.sys.path,int32(0),pwd);
    end

    X = py.numpy.array(X);  
    
    % 预测结果
    results = py.Bagging_climate_predictor2.predict(X);
    df_out = double(results);  
  
end
