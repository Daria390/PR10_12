"""Модуль візуалізації: інтерактивні графіки Bokeh."""
import os

import numpy as np
from bokeh.io import save
from bokeh.layouts import gridplot
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from bokeh.resources import INLINE

# Кольори для регіонів
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]


class Dashboard:
    """Клас для побудови графіків і збереження їх у HTML-файли."""

    def __init__(self, config):
        self._config = config   # налаштування: розміри графіків, папка результатів

    # Допоміжні методи
    def _new_figure(self, title, x_label, y_label, **kwargs):
        """Створює порожній графік із заголовком, підписами осей і сіткою."""
        fig = figure(title=title, width=self._config["chart_width"],
                     height=self._config["chart_height"],
                     tools="pan,wheel_zoom,box_zoom,reset,save", **kwargs)
        fig.xaxis.axis_label = x_label
        fig.yaxis.axis_label = y_label
        fig.xgrid.grid_line_alpha = 0.4   # прозорість сітки
        fig.ygrid.grid_line_alpha = 0.4
        return fig

    def _region_colors(self, data):
        """Повертає словник "регіон -> колір", щоб на всіх графіках колір регіону був однаковий."""
        regions = sorted(data["region"].unique())
        return {region: COLORS[i % len(COLORS)] for i, region in enumerate(regions)}

    # Графіки
    def line_chart(self, data):
        """Лінійний графік: сума продажів за місяцями для кожного регіону."""
        data = data.copy()
        data["month"] = data["date"].dt.strftime("%Y-%m")
        # Зведена таблиця: рядки — місяці, стовпці — регіони
        table = data.pivot_table(index="month", columns="region", values="sales",
                                 aggfunc="sum", fill_value=0)
        months = list(table.index)
        colors = self._region_colors(data)

        fig = self._new_figure("Динаміка продажів за місяцями", "Місяць",
                               "Сума продажів, грн", x_range=months)
        fig.xaxis.major_label_orientation = 1.0   # нахил підписів осі X

        points = []
        for region in table.columns:
            values = list(table[region])
            fig.line(months, values, line_width=2, color=colors[region], legend_label=region)
            points.append(fig.scatter(months, values, size=6, color=colors[region], name=region))

        # Підказка при наведенні курсора на точку
        fig.add_tools(HoverTool(renderers=points, tooltips=[
            ("Регіон", "$name"), ("Місяць", "@x"), ("Сума", "@y{0,0}")]))
        fig.legend.location = "top_left"
        fig.legend.click_policy = "hide"   # клік по легенді ховає лінію
        return fig

    def bar_chart(self, data):
        """Стовпчаста діаграма: загальна сума продажів за регіонами."""
        totals = data.groupby("region")["sales"].sum().reset_index()
        colors = self._region_colors(data)
        totals["color"] = totals["region"].map(colors)

        fig = self._new_figure("Загальні продажі за регіонами", "Регіон",
                               "Сума продажів, грн", x_range=list(totals["region"]))
        fig.vbar(x="region", top="sales", width=0.6, color="color",
                 source=ColumnDataSource(totals))
        fig.y_range.start = 0
        fig.add_tools(HoverTool(tooltips=[("Регіон", "@region"), ("Сума", "@sales{0,0}")]))
        return fig

    def scatter_chart(self, data):
        """Діаграма розсіювання: залежність суми продажу від кількості товарів."""
        colors = self._region_colors(data)
        fig = self._new_figure("Залежність суми продажу від кількості",
                               "Кількість, шт.", "Сума продажу, грн")
        for region in sorted(data["region"].unique()):
            part = data[data["region"] == region]   # рядки одного регіону
            fig.scatter("quantity", "sales", source=ColumnDataSource(part), size=7,
                        alpha=0.6, color=colors[region], legend_label=region)
        fig.add_tools(HoverTool(tooltips=[("Регіон", "@region"), ("Кількість", "@quantity"),
                                          ("Сума", "@sales{0,0}")]))
        fig.legend.location = "top_left"
        fig.legend.click_policy = "hide"
        return fig

    def histogram(self, data):
        """Гістограма: розподіл сум продажів."""
        # numpy рахує, скільки значень потрапило в кожен інтервал
        counts, edges = np.histogram(data["sales"], bins=self._config["hist_bins"])
        source = ColumnDataSource({"top": counts, "left": edges[:-1], "right": edges[1:]})

        fig = self._new_figure("Розподіл сум продажів", "Сума продажу, грн", "Кількість продажів")
        fig.quad(top="top", bottom=0, left="left", right="right", source=source,
                 fill_color="#1f77b4", line_color="white")
        fig.add_tools(HoverTool(tooltips=[("Від", "@left{0,0}"), ("До", "@right{0,0}"),
                                          ("Кількість", "@top")]))
        return fig

    # Збереження
    def build(self, data):
        """Будує всі графіки та зберігає їх у HTML. Повертає список створених файлів."""
        if data.empty:
            raise ValueError("Немає даних для побудови графіків.")

        folder = self._config["output_dir"]
        os.makedirs(folder, exist_ok=True)
        files = []

        # 1. Дашборд: усі чотири графіки в одному файлі
        layout = gridplot([[self.line_chart(data), self.bar_chart(data)],
                           [self.scatter_chart(data), self.histogram(data)]])
        path = os.path.join(folder, "dashboard.html")
        save(layout, filename=path, title="Дашборд продажів", resources=INLINE)
        files.append(path)

        # 2. Кожен графік також окремим файлом, графік створюється заново
        charts = {"line": self.line_chart, "bar": self.bar_chart,
                  "scatter": self.scatter_chart, "histogram": self.histogram}
        for name, make_chart in charts.items():
            path = os.path.join(folder, f"chart_{name}.html")
            save(make_chart(data), filename=path, title=f"Графік: {name}", resources=INLINE)
            files.append(path)
        return files
