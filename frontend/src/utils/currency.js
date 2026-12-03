export const USD_TO_INR_RATE = 92.97;

/**
 * Formats an INR amount using Indian numbering (₹1,250.00, ₹12.50, ₹0.0250).
 * Never displays USD ($).
 */
export function formatINR(inrAmount = 0) {
  const inr = typeof inrAmount === 'number' ? inrAmount : parseFloat(inrAmount || 0);
  if (Number.isNaN(inr) || inr === 0) return '₹0.00';
  const abs = Math.abs(inr);
  if (abs < 0.01) {
    return `₹${inr.toLocaleString('en-IN', { minimumFractionDigits: 4, maximumFractionDigits: 4 })}`;
  }
  if (abs < 1) {
    return `₹${inr.toLocaleString('en-IN', { minimumFractionDigits: 4, maximumFractionDigits: 4 })}`;
  }
  return `₹${inr.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatDualCurrency(amount = 0, isDirectInr = false) {
  const num = typeof amount === 'number' ? amount : parseFloat(amount || 0);
  const inr = isDirectInr ? num : num * USD_TO_INR_RATE;
  return formatINR(inr);
}

export function formatPricePair(usdOrInrAmount = 0) {
  const num = typeof usdOrInrAmount === 'number' ? usdOrInrAmount : parseFloat(usdOrInrAmount || 0);
  const inr = num > 50 ? num : num * USD_TO_INR_RATE;
  return {
    inr: formatINR(inr),
  };
}
