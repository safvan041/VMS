document.addEventListener("DOMContentLoaded", () => {
  const typeField = document.querySelector('[name="status"]');
  const conditionalFields = document.querySelectorAll("[data-vehicle-type-field]");

  if (!typeField || !conditionalFields.length) return;

  const updateConditionalFields = () => {
    conditionalFields.forEach((container) => {
      const isVisible = container.dataset.vehicleTypeField === typeField.value;
      container.hidden = !isVisible;
      container.querySelectorAll("input, select, textarea").forEach((field) => {
        field.disabled = !isVisible;
        field.required = isVisible;
      });
    });
  };

  typeField.addEventListener("change", updateConditionalFields);
  updateConditionalFields();
});
