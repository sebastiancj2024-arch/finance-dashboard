/* The valuation model: a discounted cash flow, run backwards.

   Free cash flow grows at one rate for ten years, then at a slower rate for good. Each year's cash is
   worth less today the longer investors wait for it. A normal DCF turns a growth rate into a value.
   This one starts from the market value and finds the growth rate that explains it. */
export const YEARS = 10;

/** Each year's cash and what it is worth today, plus the value of everything after year ten. */
export function schedule(cash, growth, { required, later }) {
  const years = [];
  for (let n = 1; n <= YEARS; n++) {
    const amount = cash * (1 + growth) ** n;
    years.push({ n, cash: amount, today: amount / (1 + required) ** n });
  }
  const after = years.at(-1).today * (1 + later) / (required - later);
  return { years, after, total: years.reduce((sum, y) => sum + y.today, 0) + after };
}

/** The yearly growth that makes the cash worth exactly the market value. null if there is no cash to grow. */
export function growthNeeded(cash, marketValue, assumptions) {
  if (!(cash > 0) || !(marketValue > 0)) return null;
  let low = -0.9, high = 5;
  for (let i = 0; i < 60; i++) {
    const middle = (low + high) / 2;
    if (schedule(cash, middle, assumptions).total < marketValue) low = middle; else high = middle;
  }
  return (low + high) / 2;
}
