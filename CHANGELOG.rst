Changelog
=============

Next release
------------------------

- Remove the ``pluggy`` dependency. Plugins are now loaded directly from their
  entry points with ``importlib.metadata``. The ``HookspecMarker`` and
  ``HookimplMarker`` decorators are kept as no-op decorators so existing plugins
  keep importing. This fixes an import error with ``pluggy`` 1.7.0 and later.

v32.0.0 - 2023-05-02
------------------------

- Add ``run_order`` field to ``BasePlugin``
  This is used to compute the order in which a plugin runs before another plugin
  in a given stage.


v31.0.0 - 2022-08-24
------------------------

- Adopt new commoncode Codebase and Resource
- Use latest skeleton
- Bump dependencies
- Drop Python 3.6 support


v30.0.0
--------

- Drop calver
- Drop six dependency
- Adopt black code style
- Use latest skeleton
- Bump dependencies


v21.1.21
---------

*2021-01-21*
- Set proper minimum version of dependencies


v21.1.15
---------------

- Drop Python 2 support and require latest version of commoncode


v20.09
-------------
- Initial release.
