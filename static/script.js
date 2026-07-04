const API = "/api";

let people = [];

// ---------- INIT ----------
document.addEventListener("DOMContentLoaded", () => {
    loadPeople();
    loadExpenses();
    loadBalances();
    loadSettleUp();

    document.getElementById("personForm").addEventListener("submit", addPerson);
    document.getElementById("expenseForm").addEventListener("submit", addExpense);
});

// ---------- PEOPLE ----------
async function loadPeople() {
    const res = await fetch(`${API}/people`);
    people = await res.json();
    renderPeopleList();
    renderPaidByDropdown();
    renderSplitCheckboxes();
}

function renderPeopleList() {
    const list = document.getElementById("peopleList");
    list.innerHTML = "";
    if (people.length === 0) {
        list.innerHTML = `<li class="empty-state">No people added yet</li>`;
        return;
    }
    people.forEach(p => {
        const li = document.createElement("li");
        li.innerHTML = `<span>${p.name}</span>
            <button class="delete-btn" onclick="deletePerson(${p.id})">✕</button>`;
        list.appendChild(li);
    });
}

function renderPaidByDropdown() {
    const select = document.getElementById("paidBy");
    select.innerHTML = "";
    people.forEach(p => {
        const option = document.createElement("option");
        option.value = p.id;
        option.textContent = p.name;
        select.appendChild(option);
    });
}

function renderSplitCheckboxes() {
    const container = document.getElementById("splitAmong");
    container.innerHTML = "";
    people.forEach(p => {
        const div = document.createElement("div");
        div.className = "checkbox-item";
        div.innerHTML = `
            <input type="checkbox" id="split-${p.id}" value="${p.id}" checked>
            <label for="split-${p.id}">${p.name}</label>
        `;
        container.appendChild(div);
    });
}

async function addPerson(e) {
    e.preventDefault();
    const nameInput = document.getElementById("personName");
    const name = nameInput.value.trim();
    if (!name) return;

    const res = await fetch(`${API}/people`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name })
    });

    if (res.ok) {
        nameInput.value = "";
        await loadPeople();
    } else {
        const data = await res.json();
        alert(data.error || "Could not add person");
    }
}

async function deletePerson(id) {
    if (!confirm("Delete this person? Their expense history will remain.")) return;
    await fetch(`${API}/people/${id}`, { method: "DELETE" });
    await loadPeople();
    await loadBalances();
    await loadSettleUp();
}

// ---------- EXPENSES ----------
async function loadExpenses() {
    const res = await fetch(`${API}/expenses`);
    const expenses = await res.json();
    const list = document.getElementById("expensesList");
    list.innerHTML = "";

    if (expenses.length === 0) {
        list.innerHTML = `<li class="empty-state">No expenses logged yet</li>`;
        return;
    }

    expenses.forEach(exp => {
        const splitNames = exp.splits.map(s => s.name).join(", ");
        const li = document.createElement("li");
        li.innerHTML = `
            <span>
                <strong>${exp.description}</strong> — ₹${exp.amount.toFixed(2)}<br>
                <small>Paid by ${exp.paid_by} · split among ${splitNames}</small>
            </span>
            <button class="delete-btn" onclick="deleteExpense(${exp.id})">✕</button>
        `;
        list.appendChild(li);
    });
}

async function addExpense(e) {
    e.preventDefault();

    const description = document.getElementById("description").value.trim();
    const amount = document.getElementById("amount").value;
    const paidBy = document.getElementById("paidBy").value;

    const checkboxes = document.querySelectorAll("#splitAmong input[type=checkbox]:checked");
    const splitAmong = Array.from(checkboxes).map(cb => parseInt(cb.value));

    if (!description || !amount || !paidBy || splitAmong.length === 0) {
        alert("Please fill all fields and select at least one person to split with.");
        return;
    }

    const res = await fetch(`${API}/expenses`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            description,
            amount: parseFloat(amount),
            paid_by: parseInt(paidBy),
            split_among: splitAmong
        })
    });

    if (res.ok) {
        document.getElementById("expenseForm").reset();
        await loadExpenses();
        await loadBalances();
        await loadSettleUp();
    } else {
        const data = await res.json();
        alert(data.error || "Could not add expense");
    }
}

async function deleteExpense(id) {
    if (!confirm("Delete this expense?")) return;
    await fetch(`${API}/expenses/${id}`, { method: "DELETE" });
    await loadExpenses();
    await loadBalances();
    await loadSettleUp();
}

// ---------- BALANCES ----------
async function loadBalances() {
    const res = await fetch(`${API}/balances`);
    const balances = await res.json();
    const list = document.getElementById("balancesList");
    list.innerHTML = "";

    if (balances.length === 0) {
        list.innerHTML = `<li class="empty-state">Add people and expenses to see balances</li>`;
        return;
    }

    balances.forEach(b => {
        let cls = "balance-zero";
        let text = "settled up";
        if (b.balance > 0.01) {
            cls = "balance-positive";
            text = `is owed ₹${b.balance.toFixed(2)}`;
        } else if (b.balance < -0.01) {
            cls = "balance-negative";
            text = `owes ₹${Math.abs(b.balance).toFixed(2)}`;
        }
        const li = document.createElement("li");
        li.innerHTML = `<span>${b.name}</span><span class="${cls}">${text}</span>`;
        list.appendChild(li);
    });
}

// ---------- SETTLE UP ----------
async function loadSettleUp() {
    const res = await fetch(`${API}/settle`);
    const transactions = await res.json();
    const list = document.getElementById("settleList");
    list.innerHTML = "";

    if (transactions.length === 0) {
        list.innerHTML = `<li class="empty-state">Everyone is settled up 🎉</li>`;
        return;
    }

    transactions.forEach(t => {
        const li = document.createElement("li");
        li.innerHTML = `<span>${t.from} → ${t.to}</span><span class="balance-negative">₹${t.amount.toFixed(2)}</span>`;
        list.appendChild(li);
    });
}
