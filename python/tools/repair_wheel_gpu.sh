#!/usr/bin/env bash
set -e
set -x

# Exclude CUDA libraries from auditwheel - users should install via nvidia-* pip packages
auditwheel repair --exclude libcublas --exclude libcublasLt --exclude libcudart --exclude libmvec -w "$2" "$1"

pip install wheel

for whl in "$2"/*.whl; do
  tmpdir=$(mktemp -d)
  unzip -q "$whl" -d "$tmpdir"
  tree "$tmpdir"

  # declare an array of libraries to patch
  plugins=("$tmpdir/musica/libmusica_cuda.so" "$tmpdir/musica/libmicm_cuda.so")


  for cuda_plugin in "${plugins[@]}"; do
    if [[ -f "$cuda_plugin" ]]; then
      echo "Found CUDA plugin: $cuda_plugin"
      echo "Before patchelf:"
      readelf -d "$cuda_plugin"

      # Use patchelf to fix the rpath and library dependencies
      patchelf --remove-rpath "$cuda_plugin"
      patchelf --set-rpath "\$ORIGIN:\$ORIGIN/../musica.libs:\$ORIGIN/../nvidia/cublas/lib:\$ORIGIN/../nvidia/cuda_runtime/lib" --force-rpath "$cuda_plugin"

      # Replace the auditwheel names (libcublas-<hash>.so.12.8.5.5) with the
      # names that the nvidia-* pip packages supply (libcublas.so.12)
      for needed in $(patchelf --print-needed "$cuda_plugin"); do
        if [[ "$needed" =~ ^(libcudart|libcublas|libcublasLt)-[0-9a-f]+\.so\.([0-9]+) ]]; then
          patchelf --replace-needed "$needed" "${BASH_REMATCH[1]}.so.${BASH_REMATCH[2]}" "$cuda_plugin"
        fi
      done
      if patchelf --print-needed "$cuda_plugin" | grep -E '^lib(cudart|cublas|cublasLt)-'; then
        echo "A bundled CUDA library name is still in $cuda_plugin"
        exit 1
      fi

      # Remove bundled CUDA libraries - users should use nvidia-* pip packages
      rm -f "$tmpdir"/musica.libs/libcudart-*.so*
      rm -f "$tmpdir"/musica.libs/libcublas-*.so*
      rm -f "$tmpdir"/musica.libs/libcublasLt-*.so*

      echo "After patchelf:"
      readelf -d "$cuda_plugin"
    else
      echo "No CUDA plugin found, skipping patchelf steps"
    fi
  done

  # Repack the wheel with correct structure
  wheel pack "$tmpdir" --dest-dir "$(dirname "$whl")"
done