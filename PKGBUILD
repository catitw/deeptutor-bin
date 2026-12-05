# Maintainer: catitw <193206636+catitw@users.noreply.github.com>

pkgname=deeptutor-bin
_pkgname=open-deeptutor
pkgver=1.7.5
pkgrel=1
pkgdesc="DeepTutor's local runtime in a native desktop window (prebuilt binary)"
arch=('x86_64')
url="https://github.com/HKUDS/DeepTutor"
license=('Apache-2.0')
depends=(
    'alsa-lib'
    'at-spi2-core'
    'bash'
    'cairo'
    'dbus'
    'expat'
    'glib2'
    'gtk3'
    'hicolor-icon-theme'
    'libcups'
    'libx11'
    'libxcb'
    'libxcomposite'
    'libxdamage'
    'libxext'
    'libxfixes'
    'libxkbcommon'
    'libxrandr'
    'mesa'
    'nspr'
    'nss'
    'pango'
    'systemd-libs'
    'tar'
)
optdepends=(
    'xdg-utils: open external links in default browser'
    'libnotify: desktop notifications'
    'libappindicator-gtk3: system tray integration'
)
provides=('deeptutor' 'open-deeptutor')
conflicts=('deeptutor' 'open-deeptutor')
options=('!strip' '!debug')
source=("${_pkgname}.sh")
source_x86_64=("Open-DeepTutor-Linux-v${pkgver}.deb::https://github.com/HKUDS/DeepTutor/releases/download/v${pkgver}/Open-DeepTutor-Linux-v${pkgver}.deb")
noextract=("Open-DeepTutor-Linux-v${pkgver}.deb")
sha256sums=('df0e8c0b21b01840f8676bab276760edf99ce930debaa693dd97c373be3ddb0a')
sha256sums_x86_64=('a4f9c47208e5b1b9e9f23ebee80f9da8fc4ef5c45003e44b2727ece9030aa769')

package() {
    bsdtar -xOf "${srcdir}/Open-DeepTutor-Linux-v${pkgver}.deb" 'data.tar*' \
        | bsdtar --no-same-owner -xf - -C "${pkgdir}"

    # Upstream .deb ships /opt/open-deeptutor with 0700 and world-writable files (0666/0777).
    chmod 755 "${pkgdir}/opt/${_pkgname}"
    chmod -R a+rX,go-w "${pkgdir}/opt/${_pkgname}"

    # Replace raw symlink with launcher wrapper supporting open-deeptutor-flags.conf.
    rm -f "${pkgdir}/usr/bin/${_pkgname}"
    install -Dm755 "${srcdir}/${_pkgname}.sh" "${pkgdir}/usr/bin/${_pkgname}"

    # Route desktop entry through the wrapper and declare WMClass for Wayland/X11 docks.
    local desktop="${pkgdir}/usr/share/applications/${_pkgname}.desktop"
    sed -i "s|^Exec=.*|Exec=/usr/bin/${_pkgname} %U|" "${desktop}"
    if ! grep -q '^StartupWMClass=' "${desktop}"; then
        printf 'StartupWMClass=%s\n' "${_pkgname}" >> "${desktop}"
    fi
    chmod 644 "${desktop}"

    install -Dm644 "${pkgdir}/opt/${_pkgname}/resources/app/LICENSE" \
        "${pkgdir}/usr/share/licenses/${pkgname}/LICENSE"
}
