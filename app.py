import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ===== НАЗВАНИЕ ПРОГРАММЫ =====
st.set_page_config(page_title="ЛЕНИВЕЦ", page_icon="🦥")
st.title("ЛЕНИВЕЦ 🦥")

rod = 3

# =====================
# ОСНОВНЫЕ ПАРАМЕТРЫ
# =====================
mode = st.selectbox("Режим", ["Город", "Горы"])

length_target = st.number_input("Длина трассы (м)", 10, 500, 140)
start_depth = st.number_input("Глубина входа (м)", 0.5, 5.0, 0.8)

max_step = st.number_input("Макс изменение % на штангу", 1, 10, 3)
max_percent = st.number_input("Максимальный %", 5, 60, 12)

# =====================
# КОРРЕКЦИЯ ГРУНТА
# =====================
soil_mode = st.selectbox(
    "Грунт / коррекция",
    ["Нормальный", "Мягкий (+)", "Жесткий (-)"]
)

if soil_mode == "Мягкий (+)":
    soil_factor = 1.3
elif soil_mode == "Жесткий (-)":
    soil_factor = 0.7
else:
    soil_factor = 1.0

manual_adjust = st.slider("Ручная коррекция %", -5, 5, 0)

# =====================
# РЕЖИМЫ
# =====================
if mode == "Город":
    start_angle = st.number_input("Угол входа (%)", -40, -5, -35)
    target_depth = st.number_input("Рабочая глубина (м)", 2.0, 10.0, 6.0)
    exit_depth = st.number_input("Глубина выхода (м)", 0.5, 3.0, 1.2)
else:
    mountain_slope = st.number_input("Уклон местности (%)", 10, 100, 40)
    exit_depth = st.number_input("Глубина выхода (м)", 0.5, 3.0, 1.2)

# =====================
# ПРЕПЯТСТВИЯ
# =====================
st.subheader("Препятствия")

obstacles = []
num_obs = st.number_input("Количество препятствий", 0, 10, 3)

for i in range(int(num_obs)):
    ox = st.number_input(f"Дистанция {i} (м)", key=f"ox{i}")
    oy = st.number_input(f"Глубина {i} (м)", key=f"oy{i}")
    obstacles.append((ox, oy))

safety = st.number_input("Запас (м)", 0.5, 3.0, 2.0)

# =====================
# РЕЛЬЕФ
# =====================
st.subheader("Рельеф")

terrain = []
points = st.number_input("Точки рельефа", 2, 20, 5)

for i in range(int(points)):
    x = st.number_input(f"X{i}", key=f"x{i}")
    y = st.number_input(f"Y{i}", key=f"y{i}")
    terrain.append((x, y))

terrain = sorted(terrain)
tx = [p[0] for p in terrain]
ty = [p[1] for p in terrain]

# =====================
# ДВИЖЕНИЕ
# =====================
def step_move(p, depth, x):
    dx = rod / np.sqrt(1 + (p/100)**2)
    dy = (p/100) * dx
    return x + dx, depth - dy

# =====================
# РАСЧЁТ
# =====================
if st.button("Рассчитать"):

    x_vals = []
    y_vals = []
    percents = []

    x = 0
    depth = start_depth
    total_length = 0

    current_p = start_angle if mode == "Город" else 30

    while total_length < length_target:

        required_depth = depth

        for ox, oy in obstacles:
            if 0 < ox - x < 40:
                required_depth = max(required_depth, oy + safety)

        depth += (required_depth - depth) * 0.05

        if mode == "Город":

            if current_p < 0:
                target_p = 0

            elif total_length < length_target * 0.6:
                target_p = 0

            else:
                remaining = length_target - total_length
                if remaining < rod:
                    remaining = rod

                depth_diff = depth - exit_depth
                target_p = (depth_diff / remaining) * 100

        else:
            remaining = length_target - total_length
            if remaining < rod:
                remaining = rod

            depth_diff = depth - exit_depth
            target_p = (depth_diff / remaining) * 100

        target_p *= soil_factor
        target_p += manual_adjust

        target_p = max(-max_percent, min(max_percent, target_p))

        if target_p > current_p:
            current_p += min(max_step, target_p - current_p)
        else:
            current_p -= min(max_step, current_p - target_p)

        current_p = max(-max_percent, min(max_percent, current_p))

        x, depth = step_move(current_p, depth, x)
        total_length += rod

        x_vals.append(x)
        y_vals.append(depth)
        percents.append(current_p)

    error = abs(depth - exit_depth)

    if error > 0.5:
        st.error(f"⚠️ Ошибка выхода: {round(error,2)} м")
    else:
        st.success(f"✅ Выход точный! Ошибка: {round(error,2)} м")

    df = pd.DataFrame({
        "Штанга": range(1, len(x_vals)+1),
        "X (м)": np.round(x_vals,2),
        "%": np.round(percents,1),
        "Глубина (м)": np.round(y_vals,2)
    })

    st.subheader("Таблица бурения")
    st.dataframe(df)

    st.info(f"Длина бурения: {round(total_length,1)} м")

    fig, ax = plt.subplots()

    ax.plot(x_vals, y_vals, marker='o', label="Бур")
    ax.plot(tx, ty, linestyle='--', label="Рельеф")

    for ox, oy in obstacles:
        ax.scatter(ox, oy)

    ax.invert_yaxis()
    ax.grid()
    ax.legend()

    st.pyplot(fig)