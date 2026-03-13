function df_out = predict_climate_adaboost(X)
%确保python环境已经载入
if count(py.sys.path,pwd) == 0
    insert(py.sys.path,int32(0),pwd);
end
X = py.numpy.array(X);  % Python 空列表

% 取得 Python 預測結果 (dict)
results = py.Adaboost_climate_predictor3.predict(X);
df_out = double(results);

end