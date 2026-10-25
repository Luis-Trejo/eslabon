import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { ProveedorEslabon } from './contexto';
import { resolverCliente } from './datos';
import { ClienteVivo } from './vivo/clienteVivo';
import { ProveedorVivo } from './vivo/contextoVivo';
import './estilos.css';

// Datos reales (public/datos/) si existen; si no, el simulado con aviso visible.
// La capa en vivo (relay local, D-033) solo se enciende sobre datos reales: nunca se mezcla con el simulado.
resolverCliente().then((cliente) => {
  const vivo = cliente.fuente === 'archivos' ? new ClienteVivo() : null;
  createRoot(document.getElementById('raiz')!).render(
    <StrictMode>
      <ProveedorEslabon cliente={cliente}>
        <ProveedorVivo cliente={vivo}>
          <App />
        </ProveedorVivo>
      </ProveedorEslabon>
    </StrictMode>,
  );
});
