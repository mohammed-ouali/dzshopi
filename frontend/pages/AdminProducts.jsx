import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { fetchProducts, fetchProductDetails, saveProduct, deleteProduct, deleteProductImage, uploadProductImage,
  invalidateProduct } from "../src/redux/slace/Product";
import { getCategories } from "../src/redux/slace/Category";

const emptyFields = { name: "", category_id: "", description: "", is_active: true };
const emptyVariant = { sku: "", price: "", stock_quantity: "", attributes: "{}", is_active: true };
const inputClass = "w-full rounded-lg border border-gray-300 p-2";

export default function AdminProducts() {
  const dispatch = useDispatch();
  const { Allproducts, total, limit, loading, error, details, detailErrors, saving, saveError, uploadError } =
    useSelector((state) => state.Product);
  const categories = useSelector((state) => state.Category.categorys);
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const [fields, setFields] = useState(emptyFields);
  const [variants, setVariants] = useState([]);
  const [file, setFile] = useState(null);
  const [message, setMessage] = useState("");
  const [formError, setFormError] = useState("");
  const [open, setOpen] = useState(false);

  useEffect(() => { dispatch(getCategories()); }, [dispatch]);
  useEffect(() => { dispatch(fetchProducts({ page, limit: 12 })); }, [dispatch, page]);
  const reset = () => {
    setEditing(null); setFields({ ...emptyFields }); setVariants([]); setFile(null);
    setFormError(""); setOpen(true);
  };
  const edit = async (id) => {
    setFormError(""); setMessage("");
    try {
      const product = details[String(id)] || await dispatch(fetchProductDetails(id)).unwrap();
      setEditing(product); setFields({ name: product.name || "", category_id: product.category_id ?? "",
        description: product.description || "", is_active: product.is_active !== false });
      setVariants((product.variants || []).map((v) => ({ ...v, attributes: JSON.stringify(v.attributes || {}) })));
      setFile(null); setOpen(true);
    } catch (err) { setFormError(typeof err === "string" ? err : "Could not load product details"); }
  };
  const submit = async (event) => {
    event.preventDefault(); setFormError(""); setMessage("");
    try {
      const parsed = variants.map((v) => {
        const attributes = JSON.parse(v.attributes || "{}");
        if (!attributes || Array.isArray(attributes) || typeof attributes !== "object") throw new Error("Attributes must be a JSON object.");
        if (!v.sku.trim() || v.price === "" || v.stock_quantity === "" ||
          !Number.isFinite(Number(v.price)) || Number(v.price) < 0 ||
          !Number.isInteger(Number(v.stock_quantity)) || Number(v.stock_quantity) < 0) throw new Error("Enter a valid SKU, price and stock for each variant.");
        const { id, sku, is_active } = v;
        return { ...(id != null ? { id } : {}), sku, price: Number(v.price),
          stock_quantity: Number(v.stock_quantity), attributes, is_active };
      });
      const values = { ...fields, category_id: Number(fields.category_id) };
      const changes = editing ? Object.fromEntries(Object.entries(values).filter(([k, v]) => v !== editing[k])) : values;
      const changedVariants = editing ? parsed.filter((v) => {
        if (v.id == null) return true;
        const old = editing.variants.find((item) => item.id === v.id);
        return !old || v.sku !== old.sku || v.price !== Number(old.price) ||
          v.stock_quantity !== Number(old.stock_quantity) || v.is_active !== old.is_active ||
          JSON.stringify(v.attributes) !== JSON.stringify(old.attributes || {});
      }).map((v) => {
        if (v.id == null) return v;
        const old = editing.variants.find((item) => item.id === v.id);
        return Object.fromEntries(Object.entries(v).filter(([k, value]) =>
          k === "id" || (k === "attributes" ? JSON.stringify(value) !== JSON.stringify(old?.[k] || {}) :
            value !== (k === "price" || k === "stock_quantity" ? Number(old?.[k]) : old?.[k]))));
      }) : parsed;
      const id = await dispatch(saveProduct({ id: editing?.id, fields: changes, image: file,
        imagePosition: editing ? Math.max(-1, ...(editing.images || []).map((img) => Number(img.position) || 0)) + 1 : 0, variants: changedVariants })).unwrap();
      dispatch(invalidateProduct(id));
      setOpen(false); setMessage("Product saved.");
      dispatch(fetchProducts({ page, limit: 12 }));
    } catch (err) {
      const id = err?.productId;
      if (id != null) {
        // Keep successful writes when a later upload or variant fails.
        const completed = err.completedVariants || [];
        const updated = variants.map((v) => {
          const saved = completed.find((item) => item.sku === v.sku);
          return saved?.id != null ? { ...v, id: saved.id } : v;
        });
        setVariants(updated);
        const savedVariants = [...(editing?.variants || [])];
        completed.forEach((v) => {
          const index = savedVariants.findIndex((old) => old.id === v.id);
          if (index >= 0) savedVariants[index] = v;
          else savedVariants.push(v);
        });
        setEditing({ ...editing, ...fields, category_id: Number(fields.category_id), id, variants: savedVariants });
        if (err.imageUploaded) setFile(null);
        dispatch(invalidateProduct(id));
      }
      setFormError(err?.message || "Could not save product.");
    }
  };
  const remove = async (id) => {
    if (!window.confirm("Delete this product?")) return;
    try { await dispatch(deleteProduct(id)).unwrap(); setMessage("Product deleted."); dispatch(fetchProducts({ page, limit: 12 })); }
    catch (err) { setFormError(String(err)); }
  };
  const upload = async (id, selectedFile) => {
    if (!selectedFile) return;
    try {
      const images = details[String(id)]?.images || [];
      const position = Math.max(-1, ...images.map((img) => Number(img.position) || 0)) + 1;
      await dispatch(uploadProductImage({ productId: id, file: selectedFile, position })).unwrap();
      dispatch(invalidateProduct(id)); await dispatch(fetchProductDetails(id)).unwrap();
      setMessage("Image uploaded.");
    } catch (err) { setFormError(typeof err === "string" ? err : "Image upload failed."); }
  };
  const removeImage = async (productId, imageId) => {
    if (!window.confirm("Delete this image?")) return;
    try {
      await dispatch(deleteProductImage({ productId, imageId })).unwrap();
      dispatch(invalidateProduct(productId));
      await dispatch(fetchProductDetails(productId)).unwrap();
      setMessage("Image deleted.");
    } catch (err) { setFormError(typeof err === "string" ? err : "Image deletion failed."); }
  };
  const updateVariant = (index, key, value) => setVariants((list) =>
    list.map((v, i) => i === index ? { ...v, [key]: value } : v));

  return (
    <main className="mx-auto max-w-5xl p-6">
      <h1 className="mb-4 text-2xl font-bold text-[#0B2E26]">Admin Products</h1>
      <button className="rounded-lg bg-[#00A86B] px-4 py-2 text-white" onClick={reset}>Add Product</button>
      {(error || saveError || uploadError || formError) && <p role="alert" className="my-3 text-red-600">{formError || saveError || uploadError || error}</p>}
      {message && <p role="status" className="my-3 text-emerald-700">{message}</p>}
      {open && <form onSubmit={submit} className="my-6 space-y-3 rounded-xl border bg-white p-4">
        <h2 className="font-bold">{editing ? "Edit Product" : "Create Product"}</h2>
        <label className="block">Name<input required className={inputClass} value={fields.name}
          onChange={(e) => setFields({ ...fields, name: e.target.value })} /></label>
        <label className="block">Category<select required className={inputClass} value={fields.category_id}
          onChange={(e) => setFields({ ...fields, category_id: e.target.value })}>
          <option value="">Select category</option>{categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select></label>
        <label className="block">Description<textarea className={inputClass} value={fields.description}
          onChange={(e) => setFields({ ...fields, description: e.target.value })} /></label>
        <label><input type="checkbox" checked={fields.is_active} onChange={(e) => setFields({ ...fields, is_active: e.target.checked })} /> Active</label>
        <label className="block">Image<input type="file" accept="image/*" onChange={(e) => setFile(e.target.files?.[0] || null)} /></label>
        {variants.map((v, index) => <fieldset key={v.id ?? `new-${index}`} className="space-y-2 rounded border p-3">
          <legend>Variant {index + 1}</legend>
          {["sku", "price", "stock_quantity", "attributes"].map((key) => <label key={key} className="block">{key}
            <input className={inputClass} value={v[key] ?? ""} onChange={(e) => updateVariant(index, key, e.target.value)} />
          </label>)}
          <label><input type="checkbox" checked={v.is_active} onChange={(e) => updateVariant(index, "is_active", e.target.checked)} /> Active</label>
          {v.id == null && <button type="button" onClick={() => setVariants((list) => list.filter((_, i) => i !== index))}>Remove variant</button>}
        </fieldset>)}
        <button type="button" className="text-emerald-700" onClick={() => setVariants([...variants, { ...emptyVariant }])}>Add variant</button>
        <div className="flex gap-3">
          <button disabled={saving} className="rounded-lg bg-[#00A86B] px-4 py-2 text-white">{saving ? "Saving..." : "Save"}</button>
          <button type="button" onClick={() => setOpen(false)}>Cancel</button>
        </div>
      </form>}
      {loading && <p>Loading products...</p>}
      <div className="mt-5 space-y-3">
        {Allproducts.map((p) => <article key={p.id} className="rounded-xl border bg-white p-4">
          <h2 className="font-bold">{p.name}</h2>
          {p.image && <img src={p.image} alt={p.name} className="my-2 h-24 w-24 object-cover" />}
          <div className="flex gap-4">
            <button onClick={() => edit(p.id)}>View / Edit</button>
            <button onClick={() => remove(p.id)} className="text-red-600">Delete</button>
          </div>
          {details[String(p.id)] && <div className="mt-3">
            <p>{details[String(p.id)].description}</p>
            {details[String(p.id)].images.map((img) => <div key={img.id}>
              <img src={img.image_url} alt={img.alt_text || p.name} className="my-2 h-20 w-20 object-cover" />
              <button className="text-red-600" onClick={() => removeImage(p.id, img.id)}>Delete image</button>
            </div>)}
            {details[String(p.id)].variants.map((v) => <p key={v.id}>{v.sku} · {v.price} DA · {v.stock_quantity} in stock</p>)}
            <label className="block">Upload image<input type="file" accept="image/*" onChange={(e) => upload(p.id, e.target.files?.[0])} /></label>
          </div>}
          {detailErrors[String(p.id)] && <p className="text-red-600">{detailErrors[String(p.id)]}</p>}
        </article>)}
      </div>
      <div className="mt-4 flex gap-4">
        <button disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
        <span>Page {page}</span>
        <button disabled={page * limit >= total} onClick={() => setPage(page + 1)}>Next</button>
      </div>
    </main>
  );
}
