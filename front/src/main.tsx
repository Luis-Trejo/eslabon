import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { ProveedorEslabon } from './contexto';
import { crearCliente } from './datos';
import './estilos.css';

const cliente = crearCliente();

createRoot(document.getElementById('raiz')!).render(
  <StrictMode>
    <ProveedorEslabon cliente={cliente}>
      <App />
    </ProveedorEslabon>
  </StrictMode>,
);
