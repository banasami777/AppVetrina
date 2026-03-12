import { useNavigate, useParams } from "react-router-dom";

import { ProductForm } from "./ProductForm";
import { StorefrontManager } from "./StorefrontManager";


export function StorefrontListPage() {
  const navigate = useNavigate();

  return (
    <StorefrontManager
      onCreateNew={() => navigate("/shop/storefront/new")}
      onEditProduct={(productId) => navigate(`/shop/storefront/${productId}/edit`)}
    />
  );
}

export function StorefrontCreatePage() {
  const navigate = useNavigate();

  return (
    <ProductForm
      onBack={() => navigate("/shop/storefront")}
      onSaved={(productId) => navigate(`/shop/storefront/${productId}/edit`)}
    />
  );
}

export function StorefrontEditPage() {
  const navigate = useNavigate();
  const { productId } = useParams<{ productId: string }>();

  if (!productId) {
    return null;
  }

  return (
    <ProductForm
      productId={productId}
      onBack={() => navigate("/shop/storefront")}
      onSaved={(savedProductId) => navigate(`/shop/storefront/${savedProductId}/edit`)}
    />
  );
}
