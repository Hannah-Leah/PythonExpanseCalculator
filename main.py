import tkinter as tk
from tkinter import ttk, messagebox, colorchooser
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    ForeignKey,
    Date,
    func
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
import datetime

#Database connection

SERVER = r"HannahLeah\SQLEXPRESS"
DATABASE = "PythonCalculator"

CONNECTION_STRING = (
    f"mssql+pyodbc://@{SERVER}/{DATABASE}"
    "?driver=ODBC+Driver+17+for+SQL+Server"
    "&trusted_connection=yes"
)

engine = create_engine(CONNECTION_STRING, echo=False)

Session = sessionmaker(bind=engine)
session = Session()

Base = declarative_base()

# database tables

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    color = Column(String(20), nullable=False)

    entries = relationship("Entry", back_populates="category")


class Entry(Base):
    __tablename__ = "entries"

    id = Column(Integer, primary_key=True)
    amount = Column(Float, nullable=False)
    date = Column(Date, nullable=False)
    description = Column(String(255))
    type = Column(String(10), nullable=False)

    category_id = Column(Integer, ForeignKey("categories.id"))
    category = relationship("Category", back_populates="entries")


# Create tables automatically
Base.metadata.create_all(engine)

# user interface window

root = tk.Tk()
root.title("Input / Output Calculator")
# make the window full screen
root.state("zoomed")
root.configure(bg="#f4f6f8")

style = ttk.Style()
style.theme_use("clam")

style.configure(
    "Treeview",
    background="white",
    foreground="black",
    rowheight=30,
    fieldbackground="white",
    font=("Segoe UI", 10)
)

style.configure(
    "Treeview.Heading",
    font=("Segoe UI", 10, "bold")
)

# functions

selected_color = "#3498db"


def refresh_categories():
    categories = session.query(Category).all()

    category_combo["values"] = [c.name for c in categories]


def update_totals():
    total_in = (
        session.query(func.sum(Entry.amount))
        .filter(Entry.type == "IN")
        .scalar()
    ) or 0

    total_out = (
        session.query(func.sum(Entry.amount))
        .filter(Entry.type == "OUT")
        .scalar()
    ) or 0

    total = total_in - total_out

    in_label.config(text=f"IN: €{total_in:.2f}")
    out_label.config(text=f"OUT: €{total_out:.2f}")
    total_label.config(text=f"TOTAL: €{total:.2f}")


def refresh_table():
    for row in tree.get_children():
        tree.delete(row)

    entries = session.query(Entry).all()

    for entry in entries:
        tree.insert(
            "",
            tk.END,
            iid=entry.id,
            values=(
                entry.id,
                f"€{entry.amount:.2f}",
                entry.date,
                entry.category.name,
                entry.type,
                entry.description
            ),
            tags=(entry.category.color,)
        )

        tree.tag_configure(
            entry.category.color,
            background=entry.category.color
        )

    update_totals()


def choose_color():
    global selected_color

    color = colorchooser.askcolor(title="Choose Category Color")

    if color[1]:
        selected_color = color[1]
        color_preview.config(bg=selected_color)


def add_category():
    name = category_name_entry.get().strip()

    if not name:
        messagebox.showerror("Error", "Please enter a category name.")
        return

    existing = session.query(Category).filter_by(name=name).first()

    if existing:
        messagebox.showerror("Error", "Category already exists.")
        return

    category = Category(
        name=name,
        color=selected_color
    )

    session.add(category)
    session.commit()

    category_name_entry.delete(0, tk.END)

    refresh_categories()

    messagebox.showinfo("Success", "Category created.")


def add_entry():
    try:
        amount = float(amount_entry.get())
    except:
        messagebox.showerror("Error", "Please enter a valid amount.")
        return

    try:
        entry_date = datetime.datetime.strptime(
            date_entry.get(),
            "%Y-%m-%d"
        ).date()
    except:
        messagebox.showerror(
            "Error",
            "Date format must be YYYY-MM-DD"
        )
        return

    category_name = category_combo.get().strip()

    if not category_name:
        messagebox.showerror("Error", "Please select a category.")
        return

    # find category
    category = session.query(Category).filter_by(
        name=category_name
    ).first()

    # see if category exists
    if category is None:
        messagebox.showerror(
            "Error",
            "Selected category does not exist."
        )
        return

    description = description_entry.get().strip()

    entry = Entry(
        amount=amount,
        date=entry_date,
        description=description,
        type=type_var.get(),
        category=category
    )

    session.add(entry)
    session.commit()

    amount_entry.delete(0, tk.END)
    description_entry.delete(0, tk.END)

    refresh_table()

    messagebox.showinfo(
        "Success",
        "Entry added."
    )

# delete

def delete_entry():
    selected = tree.selection()

    if not selected:
        messagebox.showerror(
            "Error",
            "Please select an entry."
        )
        return

    entry_id = int(selected[0])

    entry = session.get(Entry, entry_id)

    if entry:
        session.delete(entry)
        session.commit()

    refresh_table()

    messagebox.showinfo("Success", "Entry deleted.")


# title of the app

title_label = tk.Label(
    root,
    text="INPUT / OUTPUT CALCULATOR",
    font=("Segoe UI", 24, "bold"),
    bg="#f4f6f8",
    fg="#2c3e50"
)

title_label.pack(pady=20)

# top section

top_frame = tk.Frame(root, bg="#f4f6f8")
# position center
top_frame.pack(pady=10)

# add entry UI

entry_frame = tk.LabelFrame(
    top_frame,
    text="Add Entry",
    font=("Segoe UI", 11, "bold"),
    padx=15,
    pady=15,
    bg="white"
)

# make sure its centred

entry_frame.grid(row=0, column=0, padx=20)

tk.Label(entry_frame, text="Amount", bg="white").grid(
    row=0,
    column=0,
    sticky="w"
)

amount_entry = tk.Entry(entry_frame, width=25)
amount_entry.grid(row=0, column=1, pady=5)

tk.Label(entry_frame, text="Date (YYYY-MM-DD)", bg="white").grid(
    row=1,
    column=0,
    sticky="w"
)

date_entry = tk.Entry(entry_frame, width=25)
date_entry.grid(row=1, column=1, pady=5)

date_entry.insert(
    0,
    datetime.date.today().strftime("%Y-%m-%d")
)

tk.Label(entry_frame, text="Category", bg="white").grid(
    row=2,
    column=0,
    sticky="w"
)

category_combo = ttk.Combobox(
    entry_frame,
    width=22,
    state="readonly"
)
category_combo.grid(row=2, column=1, pady=5)

tk.Label(entry_frame, text="Description", bg="white").grid(
    row=3,
    column=0,
    sticky="w"
)

description_entry = tk.Entry(entry_frame, width=25)
description_entry.grid(row=3, column=1, pady=5)

type_var = tk.StringVar(value="IN")

tk.Radiobutton(
    entry_frame,
    text="Deposit",
    variable=type_var,
    value="IN",
    bg="white"
).grid(row=4, column=0)

tk.Radiobutton(
    entry_frame,
    text="Outflow",
    variable=type_var,
    value="OUT",
    bg="white"
).grid(row=4, column=1)

add_entry_button = tk.Button(
    entry_frame,
    text="Add Entry",
    command=add_entry,
    bg="#27ae60",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    width=22
)

add_entry_button.grid(
    row=5,
    column=0,
    columnspan=2,
    pady=10
)

# category UI

category_frame = tk.LabelFrame(
    top_frame,
    text="Create Category",
    font=("Segoe UI", 11, "bold"),
    padx=15,
    pady=15,
    bg="white"
)
# position center
category_frame.grid(row=0, column=1, padx=20)

tk.Label(
    category_frame,
    text="Category Name",
    bg="white"
).pack(anchor="w")

category_name_entry = tk.Entry(category_frame, width=25)
category_name_entry.pack(pady=5)

color_preview = tk.Label(
    category_frame,
    bg=selected_color,
    width=20,
    height=2
)

color_preview.pack(pady=10)

choose_color_button = tk.Button(
    category_frame,
    text="Choose Color",
    command=choose_color,
    bg="#2980b9",
    fg="white",
    width=20
)

choose_color_button.pack(pady=5)

add_category_button = tk.Button(
    category_frame,
    text="Add Category",
    command=add_category,
    bg="#8e44ad",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    width=20
)

add_category_button.pack(pady=10)

# totals

totals_frame = tk.Frame(root, bg="#f4f6f8")
totals_frame.pack(pady=20)

in_label = tk.Label(
    totals_frame,
    text="IN: €0.00",
    font=("Segoe UI", 14, "bold"),
    bg="#2ecc71",
    fg="white",
    padx=20,
    pady=10
)

in_label.pack(side="left", padx=20)

out_label = tk.Label(
    totals_frame,
    text="OUT: €0.00",
    font=("Segoe UI", 14, "bold"),
    bg="#e74c3c",
    fg="white",
    padx=20,
    pady=10
)

out_label.pack(side="left", padx=20)

total_label = tk.Label(
    totals_frame,
    text="TOTAL: €0.00",
    font=("Segoe UI", 14, "bold"),
    bg="#34495e",
    fg="white",
    padx=20,
    pady=10
)

total_label.pack(side="left", padx=20)

# table

table_frame = tk.Frame(root, bg="#f4f6f8")
table_frame.pack(fill="both", expand=True, padx=20, pady=10)

columns = (
    "ID",
    "Amount",
    "Date",
    "Category",
    "Type",
    "Description"
)

tree = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings"
)

for col in columns:
    tree.heading(col, text=col)
    tree.column(col, width=150)

tree.pack(fill="both", expand=True)

# delete button

delete_button = tk.Button(
    root,
    text="Delete Selected Entry",
    command=delete_entry,
    bg="#c0392b",
    fg="white",
    font=("Segoe UI", 11, "bold"),
    padx=20,
    pady=10
)

delete_button.pack(pady=15)

# refresh / initial load

refresh_categories()
refresh_table()

# start app

root.mainloop()