const API_BASE = window.SMART_CROP_API_BASE || "http://127.0.0.1:8000";

const presets = {
  alluvial: { N: 90, P: 45, K: 40, ph: 6.3, region: "West Bengal", temperature: 26, humidity: 82, rainfall: 220 },
  black: { N: 110, P: 50, K: 55, ph: 7.1, region: "Maharashtra", temperature: 29, humidity: 52, rainfall: 85 },
  sandy: { N: 80, P: 40, K: 45, ph: 7.0, region: "Punjab", temperature: 24, humidity: 55, rainfall: 70 },
};

let chart;
let lastResponse;
let lastDiseaseResponse;
let selectedDiseaseFile;
let diseasePreviewUrl;
let currentLanguage = "en";
let apiOnline = false;

const $ = (id) => document.getElementById(id);
const languageData = window.SmartCropLanguages || {
  options: [{ code: "en", name: "English", native: "English", locale: "en-IN" }],
  translations: { en: {} },
};

function t(key) {
  const language = languageData.translations[currentLanguage] || {};
  return language[key] || languageData.translations.en[key] || key;
}

function populateLanguageSelector() {
  const selector = $("languageSelect");
  selector.innerHTML = languageData.options
    .map(
      (language) =>
        `<option value="${language.code}">${language.native} · ${language.name}</option>`
    )
    .join("");
  selector.value = currentLanguage;
}

function applyLanguage(code) {
  currentLanguage = languageData.translations[code] ? code : "en";
  document.documentElement.lang = currentLanguage;
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.placeholder = t(element.dataset.i18nPlaceholder);
  });
  $("languageSelect").value = currentLanguage;
  localStorage.setItem("smart-crop-language", currentLanguage);
  setStatus(apiOnline);
  if (!$("weatherBtn").disabled) $("weatherBtn").textContent = t("auto_weather");
  if (!$("diseaseBtn").disabled) $("diseaseBtn").textContent = t("analyze_photo");
  if (!$("recommendBtn").disabled) {
    $("recommendBtn").querySelector("span").textContent = t("analyze_farm");
  }
  if (lastResponse) {
    const [best, ...alternatives] = lastResponse.recommendations;
    renderHero(best);
    renderAlternatives(alternatives);
    renderChart(best);
    renderAdvice(best);
  }
  if (lastDiseaseResponse) renderDisease(lastDiseaseResponse);
}

function setStatus(online) {
  apiOnline = online;
  const pill = $("apiStatus");
  pill.className = `status-pill ${online ? "online" : "offline"}`;
  pill.innerHTML = `<span></span> ${online ? t("api_online") : t("api_offline")}`;
}

async function checkHealth() {
  try {
    const response = await fetch(`${API_BASE}/api/health`);
    if (!response.ok) throw new Error();
    const data = await response.json();
    setStatus(data.model_loaded);
  } catch {
    setStatus(false);
  }
}

function syncRange(numberId, rangeId) {
  $(numberId).addEventListener("input", () => {
    $(rangeId).value = $(numberId).value;
  });
  $(rangeId).addEventListener("input", () => {
    $(numberId).value = $(rangeId).value;
  });
}

["N", "P", "K"].forEach((field) => syncRange(field, `${field}Range`));

$("preset").addEventListener("change", (event) => {
  const preset = presets[event.target.value];
  if (!preset) return;
  Object.entries(preset).forEach(([key, value]) => {
    if ($(key)) $(key).value = value;
  });

  ["N", "P", "K"].forEach((field) => {
    $(`${field}Range`).value = preset[field];
  });
});

document.querySelectorAll(".mobile-nav [data-target]").forEach((button) => {
  button.addEventListener("click", () => {
    const target = $(button.dataset.target);
    if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
  });
});

$("mobileAnalyze").addEventListener("click", () => {
  $("recommendBtn").click();
});

function setDiseasePreview(file) {
  $("diseaseError").textContent = "";
  const allowed = ["image/jpeg", "image/png", "image/webp"];
  if (!allowed.includes(file.type)) {
    $("diseaseError").textContent = t("invalid_image");
    return;
  }
  if (file.size > 8 * 1024 * 1024) {
    $("diseaseError").textContent = t("image_too_large");
    return;
  }

  selectedDiseaseFile = file;
  if (diseasePreviewUrl) URL.revokeObjectURL(diseasePreviewUrl);
  diseasePreviewUrl = URL.createObjectURL(file);
  $("diseasePreview").src = diseasePreviewUrl;
  $("diseasePreview").hidden = false;
  $("uploadPrompt").hidden = true;
  $("diseaseFileName").textContent =
    `${file.name} · ${(file.size / 1024 / 1024).toFixed(2)} MB`;
  $("diseaseBtn").disabled = false;
}

$("diseasePhoto").addEventListener("change", (event) => {
  if (event.target.files[0]) setDiseasePreview(event.target.files[0]);
});
$("diseaseCamera").addEventListener("change", (event) => {
  if (event.target.files[0]) setDiseasePreview(event.target.files[0]);
});

const uploadZone = $("uploadZone");
["dragenter", "dragover"].forEach((eventName) => {
  uploadZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    uploadZone.classList.add("dragging");
  });
});
["dragleave", "drop"].forEach((eventName) => {
  uploadZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    uploadZone.classList.remove("dragging");
  });
});
uploadZone.addEventListener("drop", (event) => {
  event.preventDefault();
  uploadZone.classList.remove("dragging");
  if (event.dataTransfer.files[0]) setDiseasePreview(event.dataTransfer.files[0]);
});

$("weatherBtn").addEventListener("click", async () => {
  const city = $("city").value.trim();
  if (!city) {
    $("weatherSource").textContent = t("weather_enter_city");
    return;
  }
  $("weatherBtn").disabled = true;
  $("weatherBtn").textContent = t("fetching");
  try {
    const response = await fetch(`${API_BASE}/api/weather?city=${encodeURIComponent(city)}`);
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Weather lookup failed");
    }
    const data = await response.json();
    $("temperature").value = data.temperature;
    $("humidity").value = data.humidity;
    $("rainfall").value = data.rainfall;
    $("weatherSource").textContent =
      `${data.city} · ${data.season} · ${data.source === "openweathermap" ? t("live_weather") : t("weather_fallback")}`;
  } catch (error) {
    $("weatherSource").textContent = error.message;
  } finally {
    $("weatherBtn").disabled = false;
    $("weatherBtn").textContent = t("auto_weather");
  }
});

function payload() {
  return {
    N: Number($("N").value),
    P: Number($("P").value),
    K: Number($("K").value),
    ph: Number($("ph").value),
    temperature: Number($("temperature").value),
    humidity: Number($("humidity").value),
    rainfall: Number($("rainfall").value),
    region: $("region").value,
    land_area_acres: Number($("land").value),
  };
}

function formatCurrency(value) {
  const language = languageData.options.find((item) => item.code === currentLanguage);
  return new Intl.NumberFormat(language?.locale || "en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value);
}

function renderHero(crop) {
  $("heroCard").innerHTML = `
    <div class="hero-top">
      <div>
        <span>${t("best_crop_match")}</span>
        <h2>${crop.crop}</h2>
        <p>${crop.risk_classification} · ${crop.demand_trend} ${t("market_demand")}</p>
      </div>
      <div class="score-badge"><strong>${crop.smart_score}</strong><small>${t("smart_score")}</small></div>
    </div>
    <div class="hero-metrics">
      <div class="hero-metric"><small>${t("estimated_profit")}</small><strong>${formatCurrency(crop.estimated_net_profit)}</strong></div>
      <div class="hero-metric"><small>${t("gross_revenue")}</small><strong>${formatCurrency(crop.estimated_gross_revenue)}</strong></div>
      <div class="hero-metric"><small>${t("mandi_price")}</small><strong>₹${crop.mandi_price_per_quintal.toLocaleString("en-IN")}/q</strong></div>
    </div>`;
}

function renderAlternatives(crops) {
  $("alternativeCards").innerHTML = crops.map((crop) => `
    <article class="alternative-card">
      <span class="rank">${t("alternative")} #${crop.rank}</span>
      <h3>${crop.crop}</h3>
      <div class="row"><span>${t("smart_score")}</span><strong>${crop.smart_score}/100</strong></div>
      <div class="row"><span>${t("market_viability")}</span><strong>${crop.market_viability}/100</strong></div>
      <div class="row"><span>${t("expected_profit")}</span><strong>${formatCurrency(crop.estimated_net_profit)}</strong></div>
      <div class="row"><span>${t("risk")}</span><strong>${crop.risk_classification}</strong></div>
    </article>`).join("");
}

function renderChart(crop) {
  const context = $("nutrientChart");
  if (chart) chart.destroy();
  chart = new Chart(context, {
    type: "bar",
    data: {
      labels: crop.nutrient_gaps.map((gap) => gap.nutrient),
      datasets: [
        {
          label: t("your_soil"),
          data: crop.nutrient_gaps.map((gap) => gap.current),
          backgroundColor: "#b8d26f",
          borderRadius: 8,
        },
        {
          label: t("ideal_requirement"),
          data: crop.nutrient_gaps.map((gap) => gap.ideal),
          backgroundColor: "#2f7658",
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: {
        legend: { position: "bottom" },
        tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${item.raw} kg/ha` } },
      },
      scales: { y: { beginAtZero: true, title: { display: true, text: t("kg_ha") } } },
    },
  });
}

function renderAdvice(crop) {
  $("adviceCard").innerHTML = `
    <span class="eyebrow">${t("soil_fertilizer")}</span>
    <h3>${t("action_plan")} ${crop.crop}</h3>
    <ul>${crop.fertilizer_advice.map((item) => `<li>${item}</li>`).join("")}</ul>`;
}

function renderDisease(data) {
  $("diseaseDiagnosis").textContent = data.diagnosis;
  $("diseaseStatus").textContent =
    `${data.analysis_status} · ${data.crop === "General" ? t("general_crop") : data.crop}`;
  $("diseaseConfidence").innerHTML =
    `<strong>${data.confidence}%</strong><small>${t("confidence")}</small>`;
  $("diseaseSeverity").textContent = `${t("severity")}: ${data.severity}`;
  $("diseaseDescription").textContent = data.description;
  $("diseaseTreatment").innerHTML =
    data.treatment.map((item) => `<li>${item}</li>`).join("");
  $("diseasePrevention").innerHTML =
    data.prevention.map((item) => `<li>${item}</li>`).join("");
  $("diseaseDisclaimer").textContent = data.disclaimer;
  $("diseaseResultImage").src = diseasePreviewUrl;
}

$("diseaseBtn").addEventListener("click", async () => {
  if (!selectedDiseaseFile) return;
  const button = $("diseaseBtn");
  $("diseaseError").textContent = "";
  button.disabled = true;
  button.textContent = t("analyzing_leaf");
  try {
    const formData = new FormData();
    formData.append("image", selectedDiseaseFile);
    const crop = $("diseaseCrop").value;
    if (crop) formData.append("crop", crop);

    const response = await fetch(`${API_BASE}/api/disease/analyze`, {
      method: "POST",
      body: formData,
    });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Plant photo analysis failed");
    }
    const data = await response.json();
    lastDiseaseResponse = data;
    $("emptyState").classList.add("hidden");
    $("results").classList.remove("hidden");
    $("cropResults").classList.add("hidden");
    $("diseaseResult").classList.remove("hidden");
    renderDisease(data);
  } catch (error) {
    $("diseaseError").textContent = error.message;
  } finally {
    button.disabled = false;
    button.textContent = t("analyze_photo");
  }
});

$("recommendBtn").addEventListener("click", async () => {
  const button = $("recommendBtn");
  $("formError").textContent = "";
  button.disabled = true;
  button.querySelector("span").textContent = t("analyzing");
  try {
    const response = await fetch(`${API_BASE}/api/recommend`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload()),
    });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "Recommendation failed");
    }
    lastResponse = await response.json();
    const [best, ...alternatives] = lastResponse.recommendations;
    $("emptyState").classList.add("hidden");
    $("results").classList.remove("hidden");
    $("diseaseResult").classList.add("hidden");
    $("cropResults").classList.remove("hidden");
    renderHero(best);
    renderAlternatives(alternatives);
    renderChart(best);
    renderAdvice(best);
  } catch (error) {
    $("formError").textContent = error.message;
  } finally {
    button.disabled = false;
    button.querySelector("span").textContent = t("analyze_farm");
  }
});

$("downloadBtn").addEventListener("click", () => {
  if (!lastResponse) return;
  const best = lastResponse.recommendations[0];
  const report = [
    "SMART CROP ADVISOR - FARM ADVISORY REPORT",
    `Region: ${lastResponse.region}`,
    `Land area: ${lastResponse.land_area_acres} acres`,
    "",
    `BEST CROP: ${best.crop}`,
    `Smart Score: ${best.smart_score}/100`,
    `Risk Classification: ${best.risk_classification}`,
    `Estimated Net Profit: ${formatCurrency(best.estimated_net_profit)}`,
    `Estimated Gross Revenue: ${formatCurrency(best.estimated_gross_revenue)}`,
    `Mandi Price: INR ${best.mandi_price_per_quintal}/quintal`,
    `Demand Trend: ${best.demand_trend}`,
    "",
    "FERTILIZER & SOIL ADVISORY",
    ...best.fertilizer_advice.map((item) => `- ${item}`),
    "",
    "ALTERNATIVE CROPS",
    ...lastResponse.recommendations.slice(1).map(
      (crop) => `${crop.rank}. ${crop.crop} - Smart Score ${crop.smart_score}/100`
    ),
  ].join("\n");

  const blob = new Blob([report], { type: "text/plain;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `crop-advisory-${best.crop.toLowerCase().replace(/\s+/g, "-")}.txt`;
  link.click();
  URL.revokeObjectURL(link.href);
});

$("languageSelect").addEventListener("change", (event) => {
  applyLanguage(event.target.value);
});
populateLanguageSelector();
applyLanguage(localStorage.getItem("smart-crop-language") || "en");
checkHealth();
