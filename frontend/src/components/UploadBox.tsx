import { useCallback, useRef, useState } from "react";

interface Props {
  onSelect: (file: File) => void;
  disabled?: boolean;
}

export default function UploadBox({ onSelect, disabled }: Props) {
  const [dragging, setDragging] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback(
    (file: File | undefined) => {
      if (!file || !file.type.startsWith("image/")) return;
      if (typeof URL.createObjectURL === "function") {
        setPreview(URL.createObjectURL(file));
      }
      onSelect(file);
    },
    [onSelect],
  );

  return (
    <div
      role="button"
      tabIndex={0}
      aria-label="Subir imagen para buscar"
      onClick={() => inputRef.current?.click()}
      onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        handleFile(e.dataTransfer.files[0]);
      }}
      className={`cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-colors ${
        dragging ? "border-amber-400 bg-amber-50" : "border-slate-300 bg-white"
      }`}
    >
      <input
        ref={inputRef}
        data-testid="file-input"
        type="file"
        accept="image/*"
        className="hidden"
        onChange={(e) => handleFile(e.target.files?.[0])}
      />
      {preview ? (
        <div className="flex flex-col items-center gap-3">
          <img
            src={preview}
            alt="Vista previa"
            className="max-h-56 rounded-lg border border-slate-200 shadow"
          />
          <p className="text-sm text-slate-600">
            Haz clic o arrastra otra imagen para cambiar
          </p>
        </div>
      ) : (
        <div>
          <p className="text-3xl">🖼️</p>
          <p className="mt-2 font-medium text-slate-700">
            Arrastra tu imagen aquí
          </p>
          <p className="text-sm text-slate-500">
            o haz clic para seleccionar (PNG, JPG, WebP…)
          </p>
        </div>
      )}
      {disabled && (
        <p className="mt-3 animate-pulse text-sm font-medium text-amber-600">
          Buscando imágenes similares…
        </p>
      )}
    </div>
  );
}
