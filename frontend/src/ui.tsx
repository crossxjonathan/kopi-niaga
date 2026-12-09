import { useQuery } from "@tanstack/react-query";
import { api, errorText } from "./api";
export const LOW_STOCK_KG = 50;
const decimal = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 3 });
const currency = new Intl.NumberFormat("id-ID", { maximumFractionDigits: 2 });
export const kg = (n: number) => decimal.format(Number(n)) + " kg";
export const money = (n: number) => "Rp " + currency.format(Number(n));
export const date = (v: string) =>
  new Date(v + "T00:00:00").toLocaleDateString("id-ID", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
export const numberOf = (kind: string, id: number) =>
  (kind === "pembelian" ? "PB-" : "PJ-") + String(id).padStart(3, "0");
export function useData<T>(key: string) {
  return useQuery<T>({
    queryKey: [key],
    queryFn: async () => (await api.get("/" + key)).data,
    retry: false,
  });
}
export function Heading({ title, sub }: { title: string; sub: string }) {
  return (
    <div className="heading">
      <h1>{title}</h1>
      <p>{sub}</p>
    </div>
  );
}
export function Failure({
  error,
  retry,
}: {
  error: unknown;
  retry: () => void;
}) {
  return (
    <div className="notice" role="alert">
      {errorText(error)} <button onClick={retry}>Coba lagi</button>
    </div>
  );
}
