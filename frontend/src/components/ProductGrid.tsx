import { ProductCard } from "./ProductCard";
import type { PublicProductListItem } from "../types";


interface ProductGridProps {
  products: PublicProductListItem[];
  onOpen: (productId: string) => void;
}

export function ProductGrid({ products, onOpen }: ProductGridProps) {
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-4">
      {products.map((product) => (
        <ProductCard key={product.id} product={product} onOpen={onOpen} compact />
      ))}
    </div>
  );
}
