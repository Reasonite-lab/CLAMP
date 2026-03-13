function df_out = predict_climate_LightGBM(X)
    %确保python环境已经载入 python环境3.12
    if count(py.sys.path,pwd) == 0 
    insert(py.sys.path,int32(0),pwd);
    end
    X = py.numpy.array(X);  % 转成 numpy 数组
    results = py.LightGBM_climate_predictor17.predict(X);
    df_out = double(results);  
end