import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { ProveedorEslabon } from './contexto';
import { resolverCliente } from './datos';
import './estilos.css';

// Datos reales (public/datos/) si existen; si no, el simulado con aviso visible.
resolverCliente().then((cliente) => {
  createRoot(document.getElementById('raiz')!).render(
    <StrictMode>
      <ProveedorEslabon cliente={cliente}>
        <App />
      </ProveedorEslabon>
    </StrictMode>,
  );
});
