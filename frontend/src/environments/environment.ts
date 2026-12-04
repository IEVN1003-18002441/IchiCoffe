// La app y la API viven en el mismo servidor (Flask sirve la app compilada en https://IP:5000),
// así que basta con rutas relativas: funciona igual en tu PC, en otra PC o en un celular de la red.
// En modo desarrollo (ng serve) proxy.conf.json manda /api y /uploads a Flask.
export const environment = {
  servidor: '',          // las fotos subidas quedan como /uploads/...
  apiUrl: '/api',
};
