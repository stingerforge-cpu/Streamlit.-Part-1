import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import io
import base64

# Настройка страницы
st.set_page_config(
    page_title="CSV Analyzer",
    page_icon="📊",
    layout="wide"
)

# Кеширование загрузки данных
@st.cache_data
def load_csv(file, encoding='utf-8', sep=','):
    """Загрузка CSV файла с кешированием"""
    try:
        df = pd.read_csv(file, encoding=encoding, sep=sep)
        return df, None
    except Exception as e:
        return None, str(e)

@st.cache_data
 def get_column_stats(df, column):
    """Получение статистики для столбца"""
    try:
        if pd.api.types.is_numeric_dtype(df[column]):
            return {
                'mean': df[column].mean(),
                'median': df[column].median(),
                'std': df[column].std(),
                'min': df[column].min(),
                'max': df[column].max(),
                'q1': df[column].quantile(0.25),
                'q3': df[column].quantile(0.75),
                'missing': df[column].isna().sum()
            }
        else:
            return {
                'unique': df[column].nunique(),
                'most_common': df[column].mode().iloc[0] if not df[column].mode().empty else None,
                'missing': df[column].isna().sum()
            }
    except Exception as e:
        return None

# Основное приложение
def main():
    st.title("📊 CSV файл Анализатор")
    st.markdown("Загрузите CSV файл для анализа данных")

    # Боковая панель для загрузки и настроек
    with st.sidebar:
        st.header("⚙️ Настройки")
        
        # Загрузка файла
        uploaded_file = st.file_uploader(
            "Выберите CSV файл",
            type=['csv'],
            help="Загрузите CSV файл для анализа"
        )
        
        # Настройки загрузки
        if uploaded_file is not None:
            col1, col2 = st.columns(2)
            with col1:
                encoding = st.selectbox(
                    "Кодировка",
                    ['utf-8', 'cp1251', 'latin1', 'iso-8859-1'],
                    index=0
                )
            with col2:
                separator = st.selectbox(
                    "Разделитель",
                    [',', ';', '\t', '|'],
                    index=0
                )
    
    # Основная область
    if uploaded_file is not None:
        # Загрузка данных
        with st.spinner("Загрузка данных..."):
            df, error = load_csv(uploaded_file, encoding, separator)
        
        if error:
            st.error(f"Ошибка загрузки файла: {error}")
            st.stop()
        
        # Информация о данных
        st.success(f"✅ Данные успешно загружены!")
        
        # Общая информация
        with st.expander("📋 Информация о данных", expanded=True):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Количество строк", df.shape[0])
            with col2:
                st.metric("Количество столбцов", df.shape[1])
            with col3:
                st.metric("Объем памяти", f"{df.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
            
            # Типы данных
            st.write("**Типы данных столбцов:**")
            dtype_df = pd.DataFrame({
                'Столбец': df.dtypes.index,
                'Тип': df.dtypes.values
            })
            st.dataframe(dtype_df, use_container_width=True, hide_index=True)
        
        # Отображение таблицы
        st.subheader("📄 Просмотр данных")
        
        # Выбор количества строк для отображения
        rows_to_show = st.slider("Количество строк для отображения", 5, 100, 10)
        st.dataframe(df.head(rows_to_show), use_container_width=True)
        
        # Выбор столбцов для анализа
        st.subheader("📊 Анализ данных")
        
        # Автоматическое определение типов столбцов
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        datetime_cols = []
        
        # Попытка распознать даты
        for col in categorical_cols[:]:  # Копия списка
            try:
                if pd.to_datetime(df[col], errors='coerce').notna().sum() > len(df) * 0.8:
                    datetime_cols.append(col)
                    categorical_cols.remove(col)
            except:
                pass
        
        # Статистический анализ
        with st.expander("📈 Статистический анализ", expanded=True):
            # Выбор столбца для статистики
            stat_col = st.selectbox(
                "Выберите столбец для статистического анализа",
                options=numeric_cols + categorical_cols + datetime_cols,
                help="Для числовых столбцов будет показана описательная статистика"
            )
            
            if stat_col:
                stats = get_column_stats(df, stat_col)
                
                if stats:
                    if stat_col in numeric_cols:
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Среднее", f"{stats['mean']:.2f}")
                        with col2:
                            st.metric("Медиана", f"{stats['median']:.2f}")
                        with col3:
                            st.metric("Станд. отклонение", f"{stats['std']:.2f}")
                        with col4:
                            st.metric("Пропуски", stats['missing'])
                        
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Минимум", f"{stats['min']:.2f}")
                        with col2:
                            st.metric("25% (Q1)", f"{stats['q1']:.2f}")
                        with col3:
                            st.metric("75% (Q3)", f"{stats['q3']:.2f}")
                        
                        # Гистограмма распределения
                        fig_hist = px.histogram(
                            df, x=stat_col, 
                            title=f"Распределение {stat_col}",
                            nbins=30
                        )
                        st.plotly_chart(fig_hist, use_container_width=True)
                        
                    elif stat_col in datetime_cols:
                        st.info(f"Столбец {stat_col} содержит даты")
                        # Конвертация в datetime
                        df[stat_col] = pd.to_datetime(df[stat_col], errors='coerce')
                        date_counts = df[stat_col].dt.date.value_counts().sort_index()
                        fig_date = px.line(
                            x=date_counts.index, y=date_counts.values,
                            title=f"Количество записей по датам ({stat_col})"
                        )
                        st.plotly_chart(fig_date, use_container_width=True)
                        
                    else:  # categorical
                        st.write(f"**Уникальных значений:** {stats['unique']}")
                        st.write(f"**Наиболее частое значение:** {stats['most_common']}")
                        st.write(f"**Пропуски:** {stats['missing']}")
                        
                        # Столбчатая диаграмма для категориальных данных
                        value_counts = df[stat_col].value_counts().head(20)
                        fig_bar = px.bar(
                            x=value_counts.index, y=value_counts.values,
                            title=f"Топ-20 значений в {stat_col}",
                            labels={'x': stat_col, 'y': 'Количество'}
                        )
                        st.plotly_chart(fig_bar, use_container_width=True)
        
        # Построение графиков
        st.subheader("📉 Визуализация данных")
        
        # Выбор столбцов для графика
        available_cols = numeric_cols + datetime_cols
        
        if len(available_cols) >= 2:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                x_col = st.selectbox("Ось X", options=available_cols, key='x_select')
            with col2:
                y_col = st.selectbox("Ось Y", options=available_cols, key='y_select')
            with col3:
                chart_type = st.selectbox(
                    "Тип графика",
                    options=["Линейный график", "Диаграмма рассеяния", "Столбчатая диаграмма", "Ящик с усами"]
                )
            
            # Цветовая кодировка (опционально)
            color_col = st.selectbox(
                "Цветовая кодировка (опционально)",
                options=["Нет"] + categorical_cols,
                key='color_select'
            )
            
            # Построение графика
            if chart_type == "Линейный график":
                fig = px.line(
                    df, x=x_col, y=y_col,
                    color=color_col if color_col != "Нет" else None,
                    title=f"Зависимость {y_col} от {x_col}",
                    labels={x_col: x_col, y_col: y_col}
                )
            elif chart_type == "Диаграмма рассеяния":
                fig = px.scatter(
                    df, x=x_col, y=y_col,
                    color=color_col if color_col != "Нет" else None,
                    title=f"Диаграмма рассеяния: {y_col} vs {x_col}",
                    labels={x_col: x_col, y_col: y_col},
                    trendline="ols" if len(df) > 1 else None
                )
            elif chart_type == "Столбчатая диаграмма":
                # Агрегация данных для столбчатой диаграммы
                agg_func = st.selectbox("Функция агрегации", ["sum", "mean", "count", "median"])
                if agg_func == "count":
                    fig_data = df.groupby(x_col).size().reset_index(name=y_col)
                    fig = px.bar(
                        fig_data, x=x_col, y=y_col,
                        title=f"Столбчатая диаграмма: {agg_func} of {y_col} by {x_col}"
                    )
                else:
                    fig = px.bar(
                        df, x=x_col, y=y_col, color=color_col if color_col != "Нет" else None,
                        title=f"Столбчатая диаграмма: {y_col} vs {x_col}"
                    )
            else:  # Box plot
                fig = px.box(
                    df, x=x_col, y=y_col,
                    color=color_col if color_col != "Нет" else None,
                    title=f"Box plot: {y_col} по категориям {x_col}"
                )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Кнопка для скачивания графика
            if st.button("💾 Сохранить график как PNG"):
                fig.write_image("plot.png")
                with open("plot.png", "rb") as f:
                    st.download_button(
                        "📥 Скачать PNG",
                        f,
                        file_name="plot.png",
                        mime="image/png"
                    )
        
        else:
            st.warning("Недостаточно числовых столбцов для построения графиков")
        
        # Корреляционная матрица
        if len(numeric_cols) >= 2:
            with st.expander("🔗 Корреляционная матрица"):
                corr_matrix = df[numeric_cols].corr()
                fig_corr = px.imshow(
                    corr_matrix,
                    text_auto=True,
                    aspect="auto",
                    title="Корреляционная матрица числовых признаков"
                )
                st.plotly_chart(fig_corr, use_container_width=True)
    
    else:
        # Отображение информации при отсутствии файла
        st.info("👈 Загрузите CSV файл в боковой панели для начала работы")
        
        # Пример кода
        with st.expander("ℹ️ Как использовать"):
            st.markdown("""
            ### Инструкция:
            1. Загрузите CSV файл через боковую панель
            2. Настройте кодировку и разделитель при необходимости
            3. Просмотрите данные в таблице
            4. Выберите столбец для статистического анализа
            5. Постройте графики зависимости между столбцами
            6. Исследуйте корреляции между признаками
            
            ### Поддерживаемые форматы:
            - CSV с разделителями: запятая, точка с запятой, табуляция
            - Кодировки: UTF-8, Windows-1251, Latin-1
            - Типы данных: числовые, текстовые, даты
            """)

if __name__ == "__main__":
    main()
