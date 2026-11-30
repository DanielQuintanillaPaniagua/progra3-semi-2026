"use strict";

const API_URL = "/api/convertir";
const form = document.getElementById("formConverter");
const inputCelsius = document.getElementById("inputCelsius");
const unitSelect = document.getElementById("unitSelect");
const modelName = document.getElementById("modelName");
const btnConvertir = document.getElementById("btnConvertir");
const btnText = document.getElementById("btnText");
const btnSpinner = document.getElementById("btnSpinner");
const resultPanel = document.getElementById("resultPanel");
const emptyState = document.getElementById("emptyState");
const resultValue = document.getElementById("resultValue");
const resultUnit = document.getElementById("resultUnit");
const cmpCelsius = document.getElementById("cmpCelsius");
const cmpFormula = document.getElementById("cmpFormula");
const formulaUnit = document.getElementById("formulaUnit");
const errorBadge = document.getElementById("errorBadge");
const errorPanel = document.getElementById("errorPanel");
const errorMsg = document.getElementById("errorMsg");
const historialCard = document.getElementById("historialCard");
const historialBody = document.getElementById("historialBody");
const btnLimpiar = document.getElementById("btnLimpiar");
let historial = [];

const unitInfo = {
    fahrenheit: { symbol: "°F", model: "modelo_f.h5", label: "Fahrenheit" },
    kelvin: { symbol: "K", model: "modelo_k.h5", label: "Kelvin" }
};

function fmt(value) {
    return Number(value).toFixed(4).replace(/\.?0+$/, "") || "0";
}
function difference(predicted, exact) { return Math.abs(predicted - exact); }
function setLoading(loading) {
    btnConvertir.disabled = loading;
    btnText.classList.toggle("d-none", loading);
    btnSpinner.classList.toggle("d-none", !loading);
}
function showError(message) {
    errorMsg.textContent = message;
    errorPanel.classList.remove("d-none");
    resultPanel.classList.add("d-none");
    emptyState.classList.add("d-none");
}
function hideError() { errorPanel.classList.add("d-none"); errorMsg.textContent = ""; }
function showResult(data) {
    const info = unitInfo[data.unidad];
    const delta = difference(data.resultado, data.formula_referencia);
    resultValue.textContent = fmt(data.resultado);
    resultUnit.textContent = info.symbol;
    cmpCelsius.textContent = `${fmt(data.celsius)} °C`;
    cmpFormula.textContent = fmt(data.formula_referencia);
    formulaUnit.textContent = info.symbol;
    errorBadge.textContent = `${fmt(delta)} ${info.symbol}`;
    errorBadge.className = delta < 0.01 ? "error-value good" : delta < 0.5 ? "error-value medium" : "error-value high";
    resultPanel.classList.remove("d-none");
    emptyState.classList.add("d-none");
}
async function fetchConversion(celsius, unidad) {
    const response = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ celsius, unidad })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `Error HTTP ${response.status}`);
    return data;
}
function addHistory(data) {
    historial.unshift({ ...data, diferencia: difference(data.resultado, data.formula_referencia) });
    if (historial.length > 10) historial.pop();
    renderHistory();
    historialCard.classList.remove("d-none");
}
function renderHistory() {
    historialBody.innerHTML = historial.map(item => `
    <tr><td>${fmt(item.celsius)} °C</td><td>${unitInfo[item.unidad].label}</td>
    <td>${fmt(item.resultado)} ${item.simbolo}</td><td>${fmt(item.formula_referencia)} ${item.simbolo}</td>
    <td>${fmt(item.diferencia)} ${item.simbolo}</td></tr>`).join("");
}
function clearHistory() {
    historial = [];
    historialBody.innerHTML = "";
    historialCard.classList.add("d-none");
}
function updateSelectedModel() {
    modelName.textContent = unitInfo[unitSelect.value].model;
    resultPanel.classList.add("d-none");
    emptyState.classList.remove("d-none");
    hideError();
}

unitSelect.addEventListener("change", updateSelectedModel);
form.addEventListener("submit", async event => {
    event.preventDefault();
    hideError();
    if (!form.checkValidity()) { form.reportValidity(); return; }
    const celsius = Number(inputCelsius.value);
    if (!Number.isFinite(celsius)) { showError("Escribe una temperatura numérica válida."); return; }
    setLoading(true);
    try {
        const data = await fetchConversion(celsius, unitSelect.value);
        showResult(data);
        addHistory(data);
    } catch (error) {
        showError(error instanceof TypeError
            ? "No se pudo conectar con el servidor. Ejecuta server.py y vuelve a intentarlo."
            : error.message);
    } finally { setLoading(false); }
});
inputCelsius.addEventListener("input", () => {
    resultPanel.classList.add("d-none");
    emptyState.classList.remove("d-none");
    hideError();
});
btnLimpiar.addEventListener("click", clearHistory);
