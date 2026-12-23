> [!WARNING]
> This branch is no longer maintained and receives no fixes.
>
> The layer is now developed in the [main](https://github.com/conan-io/meta-conan/tree/main) branch. See the [supported releases](https://github.com/conan-io/meta-conan/tree/main#supported-releases) and the [branch policy](https://github.com/conan-io/meta-conan/tree/main#branches). To move your bitbake recipes, see [Migrating from the previous conan.bbclass](https://github.com/conan-io/meta-conan/blob/main/docs/migration.md).

# Meta Conan

[![Build Status](https://ci.conan.io/job/meta-conan/job/master/badge/icon)](https://ci.conan.io/job/meta-conan/job/master/)

Introduction
------------

This layer collects recipes required to use the Conan Package Manager client in the Yocto builds.
With this layer you can write simple Bitbake recipes to retrieve and deploy Conan packages from an Artifactory repository.

*conan-mosquitto_1.4.15.bb*
```
    inherit conan

    DESCRIPTION = "An open source MQTT broker"
    LICENSE = "EPL-1.0"

    CONAN_PKG = "mosquitto/1.4.15@bincrafters/stable"
````

Read how to use this layer in the Conan documentation: https://docs.conan.io/en/latest/integrations/cross_platform/yocto.html

Requirements
------------

This layer depends on the `meta-python` layer: https://layers.openembedded.org/layerindex/branch/thud/layer/meta-python/


License
-------
[MIT](https://github.com/conan-io/conan/blob/develop/LICENSE.md)
