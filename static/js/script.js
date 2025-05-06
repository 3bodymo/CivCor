const dropArea = document.getElementById("drop-area");
const fileInput = document.getElementById("file-input");
const selectFileBtn = document.getElementById("select-file");
const selectedFileSection = document.getElementById("selected-file");
const fileNameElement = document.querySelector(".filename");
const fileSizeElement = document.querySelector(".filesize");
const processBtn = document.getElementById("process-btn");
const processingLoader = document.getElementById("processing-loader");
const resultsContainer = document.getElementById("results-container");
const downloadExcelBtn = document.getElementById("download-excel");
const newAnalysisBtn = document.getElementById("new-analysis");
const riskLevelElement = document.getElementById("risk-level");
const analysisContentElement = document.getElementById("analysis-content");
const riskFactorsElement = document.getElementById("risk-factors");
const justificationContentElement = document.getElementById(
  "justification-content"
);

// Risk gauge chart
let riskGaugeChart = null;

// Current results data
let currentResults = null;

// Event Listeners
selectFileBtn.addEventListener("click", () => fileInput.click());

fileInput.addEventListener("change", (e) => {
  handleFileSelection(e.target.files);
});

// Drag and drop events
["dragenter", "dragover", "dragleave", "drop"].forEach((eventName) => {
  dropArea.addEventListener(eventName, preventDefaults, false);
});

function preventDefaults(e) {
  e.preventDefault();
  e.stopPropagation();
}

["dragenter", "dragover"].forEach((eventName) => {
  dropArea.addEventListener(eventName, highlight, false);
});

["dragleave", "drop"].forEach((eventName) => {
  dropArea.addEventListener(eventName, unhighlight, false);
});

function highlight() {
  dropArea.classList.add("highlight");
}

function unhighlight() {
  dropArea.classList.remove("highlight");
}

dropArea.addEventListener("drop", handleDrop, false);

function handleDrop(e) {
  const dt = e.dataTransfer;
  const files = dt.files;
  handleFileSelection(files);
}

// Process button event
processBtn.addEventListener("click", processForm);

// New analysis button event
newAnalysisBtn.addEventListener("click", () => {
  resetUI();
});

// Download Excel button event
downloadExcelBtn.addEventListener("click", () => {
  if (currentResults && currentResults.excel_path) {
    window.open(currentResults.excel_path, "_blank");
  }
});

// Handle file selection
function handleFileSelection(files) {
  if (files.length > 0) {
    const file = files[0];

    // Check if it's a PDF
    if (file.type === "application/pdf") {
      // Display file info
      fileNameElement.textContent = file.name;
      fileSizeElement.textContent = formatFileSize(file.size);
      selectedFileSection.style.display = "flex";
      processBtn.disabled = false;
    } else {
      alert("Please select a PDF file");
      resetFileSelection();
    }
  }
}

// Format file size
function formatFileSize(bytes) {
  if (bytes === 0) return "0 Bytes";
  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i];
}

// Process the form
async function processForm() {
  if (!fileInput.files[0]) {
    alert("Please select a file first");
    return;
  }

  // Show processing loader
  processingLoader.style.display = "block";
  resultsContainer.style.display = "none";
  processBtn.disabled = true;

  const formData = new FormData();
  formData.append("pdf_file", fileInput.files[0]);

  try {
    const response = await fetch("/api/process-form", {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || "Error processing form");
    }

    const data = await response.json();
    currentResults = data;

    // Hide loader and show results
    processingLoader.style.display = "none";
    resultsContainer.style.display = "block";

    // Display results
    displayResults(data);
  } catch (error) {
    // Hide loader and show error
    processingLoader.style.display = "none";
    alert(`Error: ${error.message}`);
    processBtn.disabled = false;
  }
}

// Display results
function displayResults(data) {
  if (data.status !== "success" || !data.analysis) {
    alert("Error processing form: " + data.message);
    return;
  }

  const analysis = data.analysis;

  // Set risk level
  const riskLevel = analysis.corruption_level.toLowerCase();
  riskLevelElement.textContent = analysis.corruption_level;
  riskLevelElement.className = "risk-level " + riskLevel;

  // Set analysis content
  analysisContentElement.innerHTML = analysis.analysis.replace(/\n/g, "<br>");

  // Set justification
  justificationContentElement.innerHTML = analysis.justification.replace(
    /\n/g,
    "<br>"
  );

  // Set risk factors (relevant Q&A)
  riskFactorsElement.innerHTML = "";
  analysis.relevant_qa.forEach((qa) => {
    const li = document.createElement("li");
    li.innerHTML = `<strong>${qa.question}</strong><br>Answer: ${qa.answer}`;
    riskFactorsElement.appendChild(li);
  });

  // Create or update risk gauge chart
  createRiskGauge(analysis.corruption_percentage);
}

// Create risk gauge chart
function createRiskGauge(percentage) {
  const ctx = document.getElementById("risk-gauge").getContext("2d");

  // Destroy previous chart if it exists
  if (riskGaugeChart) {
    riskGaugeChart.destroy();
  }

  // Determine color based on percentage
  let color = "#2ecc71"; // green for low risk
  if (percentage > 66) {
    color = "#e74c3c"; // red for high risk
  } else if (percentage > 33) {
    color = "#f39c12"; // yellow for medium risk
  }

  // Create new chart
  riskGaugeChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      datasets: [
        {
          data: [percentage, 100 - percentage],
          backgroundColor: [color, "#ecf0f1"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      cutout: "70%",
      circumference: 180,
      rotation: 270,
      plugins: {
        tooltip: {
          enabled: false,
        },
        legend: {
          display: false,
        },
        title: {
          display: true,
          text: percentage + "%",
          position: "bottom",
          font: {
            size: 24,
            weight: "bold",
          },
          padding: {
            top: 30,
          },
        },
      },
      animation: {
        animateRotate: true,
        animateScale: true,
      },
    },
  });
}

// Reset UI
function resetUI() {
  // Hide results and loader
  resultsContainer.style.display = "none";
  processingLoader.style.display = "none";

  // Reset file selection
  resetFileSelection();

  // Reset current results
  currentResults = null;

  // Destroy chart
  if (riskGaugeChart) {
    riskGaugeChart.destroy();
    riskGaugeChart = null;
  }
}

// Reset file selection
function resetFileSelection() {
  fileInput.value = "";
  selectedFileSection.style.display = "none";
  fileNameElement.textContent = "No file selected";
  fileSizeElement.textContent = "";
  processBtn.disabled = true;
}
