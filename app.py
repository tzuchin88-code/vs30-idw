import streamlit as st
import numpy as np
import pandas as pd
import os

st.set_page_config(page_title='台北盆地 Vs30 IDW 空間推估系統', layout='wide')
st.title('🌐 台北盆地 Vs30 空間反距離權重內插推估系統 (IDW)')

excel_filename = '8孔.xlsx'

if not os.path.exists(excel_filename):
    st.error(f'❌ 在資料夾內找不到 【{excel_filename}】 檔案！請確保將該 Excel 檔放在同一個資料夾。')
    st.stop()
else:
    df_raw = pd.read_excel(excel_filename)
    df_db = df_raw.iloc[:, :5].copy()
    df_db.columns = ['BH', 'mean', 'sd', 'lon', 'lat']

st.sidebar.header('🕹️ 請輸入查詢工址')
target_lon = st.sidebar.number_input('任意點 經度 (Longitude)', value=121.5000, format='%.4f')
target_lat = st.sidebar.number_input('任意點 緯度 (Latitude)', value=25.0800, format='%.4f')
p_power = st.sidebar.slider('IDW 距離權重次方 (p-power)', min_value=1, max_value=5, value=4, step=1)

if st.sidebar.button('🚀 現場執行 IDW 空間推估'):
    with st.spinner('正在進行全區孔位距離計算與 IDW 空間加權...'):
        target_x = 250000 + (target_lon - 121.0) * 99430.2
        target_y = 2765000 + (target_lat - 25.0) * 110741.4
        
        df_calc = df_db.copy()
        df_calc['X'] = 250000 + (df_calc['lon'] - 121.0) * 99430.2
        df_calc['Y'] = 2765000 + (df_calc['lat'] - 25.0) * 110741.4
        
        df_calc['dist'] = np.sqrt((df_calc['X'] - target_x)**2 + (df_calc['Y'] - target_y)**2)
        df_calc_sorted = df_calc.sort_values('dist')
        
        nearest_bh = df_calc_sorted.iloc[0]['BH']
        nearest_dist = df_calc_sorted.iloc[0]['dist']
        
        df_calc['weight'] = 1.0 / (df_calc['dist'] ** p_power + 1e-6)
        total_weight = np.sum(df_calc['weight'])
        
        idw_vs30 = np.sum(df_calc['mean'] * df_calc['weight']) / total_weight
        idw_sd = np.sum(df_calc['sd'] * df_calc['weight']) / total_weight
        
        if idw_vs30 > 360:
            site_class = '第一類地盤 (堅實地盤)'
        elif 180 <= idw_vs30 <= 360:
            site_class = '第二類地盤 (普通地盤)'
        else:
            site_class = '第三類地盤 (軟弱地盤)'
            
        st.success('🎉 IDW 空間推估計算完成！')
        
        # 這裡改成兩欄，把座標顯示徹底刪除
        c1, c2 = st.columns(2)
        c1.metric(label='📊 推估 Vs30 平均值', value=f'{idw_vs30:.2f} m/s')
        c2.metric(label='📉 空間內插隨機標準差 (SD)', value=f'{idw_sd:.2f} m/s')
        
        st.info(f'💡 本工址距離最近的真實孔位為 **{nearest_bh}**，實體距離約為 **{nearest_dist:.1f}** 公尺。')
        st.write(f'### 📋 依據內政部《建築物耐震設計規範》，本點位判定為：**{site_class}**')
        
        st.subheader('🎯 本次推估之各已知孔「影響力權重百分比」分析')
        df_calc["權重貢獻度 (%)"] = (df_calc['weight'] / total_weight) * 100
        df_share = df_calc[['BH', 'mean', 'sd', 'dist', '權重貢獻度 (%)']].sort_values('dist')
        df_share.columns = ['鑽孔名稱', '原孔 Vs30 平均', '原孔 SD', '與工址距離 (m)', '權重貢獻度 (%)']
        st.dataframe(df_share.style.format({'與工址距離 (m)': '{:.1f}', '權重貢獻度 (%)': '{:.2f}%'}))

st.subheader('📊 資料庫：目前已載入的 8 孔真實數據總覽')
st.dataframe(df_db)