# Documentación Odoo 18

## Oficial

- Portada developer: https://www.odoo.com/documentation/18.0/developer.html
- Tutorial Server Framework 101 (empezar aquí):
  https://www.odoo.com/documentation/18.0/developer/tutorials/server_framework_101.html

### Referencia

- ORM (modelos, campos, api.depends, constrains):
  https://www.odoo.com/documentation/18.0/developer/reference/backend/orm.html
- Manifest:
  https://www.odoo.com/documentation/18.0/developer/reference/backend/module.html
- Seguridad (ACL, grupos, record rules):
  https://www.odoo.com/documentation/18.0/developer/reference/backend/security.html
- Vistas XML:
  https://www.odoo.com/documentation/18.0/developer/reference/user_interface/view_architectures.html
- Tests:
  https://www.odoo.com/documentation/18.0/developer/reference/backend/testing.html
- Licencias (OPL-1, OEEL-1, LGPL):
  https://www.odoo.com/documentation/18.0/legal/licenses.html

### Estilo

- Coding guidelines de Odoo:
  https://www.odoo.com/documentation/18.0/contributing/development/coding_guidelines.html
- Guía de contribución OCA:
  https://github.com/OCA/odoo-community.org/blob/master/website/Contribution/CONTRIBUTING.rst

## Herramientas

- Plantilla de repos OCA (copier): https://github.com/OCA/oca-addons-repo-template
- pylint-odoo (reglas del linter): https://github.com/OCA/pylint-odoo
- OdooLS, configuración de odools.toml:
  https://github.com/odoo/odoo-ls/wiki/3.-Configuration-files

## Código de referencia local

- `../odoo/addons/`: módulos oficiales, el mejor ejemplo de cómo se hacen las cosas
- `../odoo/odoo/addons/base/`: modelos base (`res.partner`, `res.users`…)
