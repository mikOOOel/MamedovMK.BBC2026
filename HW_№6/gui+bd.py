import sqlite3
import sys

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget,
    QVBoxLayout, QFormLayout,
    QLabel, QLineEdit, QSpinBox, QComboBox, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox,
)


class Database:
    def __init__(self, path):
        # isolation_level=None - автосохранение, commit() не нужен
        self.conn = sqlite3.connect(path, isolation_level=None)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS customers(
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL
            )""")
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS orders(
                id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                product TEXT NOT NULL,
                quan INTEGER NOT NULL CHECK(quan > 0),
                FOREIGN KEY(customer_id) REFERENCES customers(id)
            )""")

    def add_customer(self, name, email):
        self.conn.execute(
            f"INSERT INTO customers(name, email) VALUES ('{name}', '{email}')")

    def get_customers(self):
        return self.conn.execute("SELECT id, name, email FROM customers").fetchall()

    def add_order(self, customer_id, product, quan):
        self.conn.execute(
            f"INSERT INTO orders(customer_id, product, quan) "
            f"VALUES ({customer_id}, '{product}', {quan})")

    def get_orders(self):
        return self.conn.execute("""
            SELECT o.id, c.name, c.email, o.product, o.quan
            FROM orders o
            JOIN customers c ON o.customer_id = c.id
        """).fetchall()

    def delete_order(self, order_id):
        self.conn.execute(f"DELETE FROM orders WHERE id = {order_id}")

    def close(self):
        self.conn.close()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = Database("shop.db")

        self.setWindowTitle("Клиенты и заказы")
        self.resize(800, 550)

        tabs = QTabWidget()
        tabs.addTab(self.customers_tab(), "Клиенты")
        tabs.addTab(self.orders_tab(), "Заказы")
        self.setCentralWidget(tabs)

        self.refresh()

    def customers_tab(self):
        self.name_input = QLineEdit()
        self.email_input = QLineEdit()
        btn = QPushButton("Добавить клиента")
        btn.clicked.connect(self.add_customer)

        form = QFormLayout()
        form.addRow(QLabel("ФИО:"), self.name_input)
        form.addRow(QLabel("Email:"), self.email_input)
        form.addRow(btn)

        self.customers_table = QTableWidget(0, 3)
        self.customers_table.setHorizontalHeaderLabels(["ID", "ФИО", "Email"])

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(self.customers_table)

        tab = QWidget()
        tab.setLayout(layout)
        return tab

    def orders_tab(self):
        self.customer_box = QComboBox()
        self.product_input = QLineEdit()
        self.quan_input = QSpinBox()
        self.quan_input.setRange(0, 10000)
        self.quan_input.setValue(1)

        btn_add = QPushButton("Добавить заказ")
        btn_add.clicked.connect(self.add_order)
        btn_del = QPushButton("Удалить выбранный заказ")
        btn_del.clicked.connect(self.delete_order)

        form = QFormLayout()
        form.addRow(QLabel("Клиент:"), self.customer_box)
        form.addRow(QLabel("Товар:"), self.product_input)
        form.addRow(QLabel("Количество:"), self.quan_input)
        form.addRow(btn_add)

        self.orders_table = QTableWidget(0, 5)
        self.orders_table.setHorizontalHeaderLabels(
            ["ID", "Клиент", "Email", "Товар", "Кол-во"])

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(self.orders_table)
        layout.addWidget(btn_del)

        tab = QWidget()
        tab.setLayout(layout)
        return tab

    def add_customer(self):
        name = self.name_input.text().strip()
        email = self.email_input.text().strip()

        if name == "":
            QMessageBox.warning(self, "Ошибка", "Введите ФИО")
            return
        if "@" not in email:
            QMessageBox.warning(self, "Ошибка", "Некорректный email")
            return

        try:
            self.db.add_customer(name, email)
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Ошибка", "Такой email уже есть")
            return

        self.name_input.clear()
        self.email_input.clear()
        self.refresh()
        QMessageBox.information(self, "Готово", "Клиент добавлен")

    def add_order(self):
        customer_id = self.customer_box.currentData()
        product = self.product_input.text().strip()
        quan = self.quan_input.value()

        if customer_id is None:
            QMessageBox.warning(self, "Ошибка", "Сначала добавьте клиента")
            return
        if product == "":
            QMessageBox.warning(self, "Ошибка", "Введите товар")
            return
        if quan <= 0:
            QMessageBox.warning(self, "Ошибка", "Количество должно быть больше 0")
            return

        self.db.add_order(customer_id, product, quan)
        self.product_input.clear()
        self.quan_input.setValue(1)
        self.refresh()
        QMessageBox.information(self, "Готово", "Заказ добавлен")

    def delete_order(self):
        row = self.orders_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите заказ в таблице")
            return

        order_id = int(self.orders_table.item(row, 0).text())
        answer = QMessageBox.question(self, "Подтверждение",
                                      f"Удалить заказ №{order_id}?")
        if answer == QMessageBox.StandardButton.Yes:
            self.db.delete_order(order_id)
            self.refresh()

    def fill_table(self, table, rows):
        table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                table.setItem(i, j, QTableWidgetItem(str(value)))

    def refresh(self):
        customers = self.db.get_customers()
        self.fill_table(self.customers_table, customers)

        # в комбобоксе показываем имя, а id храним внутри
        self.customer_box.clear()
        for cid, name, email in customers:
            self.customer_box.addItem(name, cid)

        self.fill_table(self.orders_table, self.db.get_orders())

    def closeEvent(self, event):
        self.db.close()
        event.accept()


app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec())
