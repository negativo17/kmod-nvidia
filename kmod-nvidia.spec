%global kmod_name nvidia

%global debug_package %{nil}

# Build flags are inherited from the kernel
%undefine _auto_set_build_flags

# %%bcond is not available in el8's RPM 4.14
%if 0%{?rhel} == 8
%bcond_without kabi
%endif
%if 0%{?rhel} >= 9
%bcond kabi 1
%endif

# kABI kernel modules only on RHEL
%if 0%{?fedora}
%bcond kabi 0
%endif

%{!?kversion: %global kversion %(uname -r)}

Name:           kmod-%{kmod_name}
Version:        620.85.02
Release:        3%{?dist}
Summary:        NVIDIA display driver kernel module
Epoch:          3
License:        NVIDIA License
URL:            http://www.nvidia.com/
ExclusiveArch:  x86_64 aarch64

Source0:        https://github.com/NVIDIA/open-gpu-kernel-modules/archive/%{version}/open-gpu-kernel-modules-%{version}.tar.gz
Patch0:         https://github.com/scaronni/open-gpu-kernel-modules/commit/38c5b5c28b2a6253d6ebf36c2be6efeec73e9d1c.patch
Patch1:         https://github.com/scaronni/open-gpu-kernel-modules/commit/0daa68bbceb54abdaa00c114e56ec0a4049d47d3.patch
Patch2:         https://github.com/scaronni/open-gpu-kernel-modules/commit/634f8230c9f854e97f486e38955a875ea7141263.patch
Patch3:         https://github.com/scaronni/open-gpu-kernel-modules/commit/5ed692c2863c78f9e02d4fa121488126eb16b45f.patch

BuildRequires:  elfutils-libelf-devel
BuildRequires:  gcc
# The run file contains precompiled C++ code for the open modules:
#   kernel-open/nvidia/nv-kernel.o_binary
#   kernel-open/nvidia-modeset/nv-modeset-kernel.o_binary
# The full open tarball requires also a c++ compiler to build those bits:
BuildRequires:  gcc-c++
BuildRequires:  kernel-devel
BuildRequires:  kernel-rpm-macros
BuildRequires:  kmod
BuildRequires:  redhat-rpm-config

Provides:       %{kmod_name}-kmod = %{?epoch:%{epoch}:}%{version}-%{release}
Requires:       module-init-tools

%if %{with kabi}
BuildRequires:  kernel-abi-stablelists
Provides:       kabi-modules = %{kversion}
%else
Requires:       kernel-uname-r = %{kversion}
%endif

%description
This package provides the proprietary NVIDIA kernel modules. It is built to
depend upon the specific ABI provided by a range of releases of the same variant
of the Linux kernel and not on any one specific build.

%prep
%autosetup -p1 -n open-gpu-kernel-modules-%{version}

%build
export SYSSRC=%{_usrsrc}/kernels/%{kversion}
export IGNORE_XEN_PRESENCE=1
export IGNORE_PREEMPT_RT_PRESENCE=1
export IGNORE_CC_MISMATCH=1
export EXTRA_CFLAGS+=" -Wno-incompatible-pointer-types"

%make_build modules

%install
export INSTALL_MOD_PATH=%{buildroot}%{_prefix}
export INSTALL_MOD_DIR=extra/%{kmod_name}

make -C %{_usrsrc}/kernels/%{kversion} -j$(nproc) modules_install M=$PWD/kernel-open

%if %{with kabi}
install -d %{buildroot}%{_sysconfdir}/depmod.d/
echo "override %{kmod_name} * weak-updates/%{kmod_name}" > %{buildroot}%{_sysconfdir}/depmod.d/kmod-%{kmod_name}.conf
%endif

# Remove the unrequired files.
rm -f %{buildroot}%{_prefix}/lib/modules/%{kversion}/modules.*

find %{buildroot} -type f -name '*.ko' | xargs %{__strip} --strip-debug
find %{buildroot} -type f -name '*.ko' | xargs xz

%if %{with kabi}

install -d %{buildroot}%{_sysconfdir}/depmod.d/
echo "override %{kmod_name} * weak-updates/%{kmod_name}" > %{buildroot}%{_sysconfdir}/depmod.d/kmod-%{kmod_name}.conf

%post
if [ -e "/boot/System.map-%{kversion}" ]; then
    %{_sbindir}/depmod -aeF "/boot/System.map-%{kversion}" "%{kversion}" > /dev/null || :
fi
modules=( $(find %{_prefix}/lib/modules/%{kversion}/extra/%{kmod_name} | grep '\.ko.xz$') )
if [ -x "%{_sbindir}/weak-modules" ]; then
    printf '%s\n' "${modules[@]}" | %{_sbindir}/weak-modules --add-modules
fi

%preun
rpm -ql kmod-%{kmod_name}-%{version}-%{release}.%{_target_cpu} | grep '\.ko.xz$' > %{_var}/run/rpm-kmod-%{kmod_name}-modules

%postun
if [ -e "/boot/System.map-%{kversion}" ]; then
    %{_sbindir}/depmod -aeF "/boot/System.map-%{kversion}" "%{kversion}" > /dev/null || :
fi
modules=( $(cat /var/run/rpm-kmod-%{kmod_name}-modules) )
rm %{_var}/run/rpm-kmod-%{kmod_name}-modules
if [ -x "%{_sbindir}/weak-modules" ]; then
    printf '%s\n' "${modules[@]}" | %{_sbindir}/weak-modules --remove-modules
fi

%else

%post
if [ -e "/boot/System.map-%{kversion}" ]; then
    %{_sbindir}/depmod -aeF "/boot/System.map-%{kversion}" "%{kversion}" > /dev/null || :
fi

%postun
if [ -e "/boot/System.map-%{kversion}" ]; then
    %{_sbindir}/depmod -aeF "/boot/System.map-%{kversion}" "%{kversion}" > /dev/null || :
fi

%endif

%files
%{_prefix}/lib/modules/%{kversion}/extra/*
%if %{with kabi}
%config %{_sysconfdir}/depmod.d/kmod-%{kmod_name}.conf
%endif

%changelog
* Tue Dec 22 2026 Simone Caronni <negativo17@gmail.com> - 3:620.85.02-3
- Restore DisplayPort CEC state after suspend.

* Fri Dec 04 2026 Simone Caronni <negativo17@gmail.com> - 3:620.85.02-2
- Drop multi tile CRTC monitors patch.

* Wed Dec 02 2026 Simone Caronni <negativo17@gmail.com> - 3:620.85.02-1
- Update to 620.85.02.
- Drop PCI sysfs config file patch, no longer needed.

* Tue Nov 24 2026 Simone Caronni <negativo17@gmail.com> - 3:620.73.04-2
- Update Thunderbolt eGPU patch, it no longer requires a patched kernel.

* Fri Nov 20 2026 Simone Caronni <negativo17@gmail.com> - 3:620.73.04-1
- Update to 620.73.04.
- Add fix for multi tile CRTC monitors.

* Thu Nov 12 2026 Simone Caronni <negativo17@gmail.com> - 3:620.70.06-2
- Re-enable D3 Power Management for 7.3.

* Wed Nov 04 2026 Simone Caronni <negativo17@gmail.com> - 3:620.70.06-1
- Update to 620.70.06.
- Add Big Screen Beyond patches.

* Wed Oct 07 2026 Simone Caronni <negativo17@gmail.com> - 3:615.78.08-1
- Update to 615.78.08.

* Tue Sep 22 2026 Simone Caronni <negativo17@gmail.com> - 3:615.71.09-2
- Add patches from Anatase (https://anatase.org/).

* Thu Sep 10 2026 Simone Caronni <negativo17@gmail.com> - 3:615.71.09-1
- Update to 615.71.09.

* Fri Aug 07 2026 Simone Caronni <negativo17@gmail.com> - 3:610.57.04-1
- Update to 610.57.04.

* Wed Jul 08 2026 Simone Caronni <negativo17@gmail.com> - 3:610.43.03-1
- Update to 610.43.03.

* Tue May 26 2026 Simone Caronni <negativo17@gmail.com> - 3:610.43.02-1
- Update to 610.43.02.

* Tue Apr 28 2026 Simone Caronni <negativo17@gmail.com> - 3:595.71.05-1
- Update to 595.71.05.

* Fri Apr 17 2026 Simone Caronni <negativo17@gmail.com> - 3:595.58.03-2
- Allow building for kABI and non-kABI (the default) scenarios.

* Tue Mar 24 2026 Simone Caronni <negativo17@gmail.com> - 3:595.58.03-1
- Update to 595.58.03.

* Thu Mar 05 2026 Simone Caronni <negativo17@gmail.com> - 3:595.45.04-1
- Update to 595.45.04.

* Thu Dec 18 2025 Simone Caronni <negativo17@gmail.com> - 3:590.48.01-1
- Update to 590.48.01.

* Thu Dec 18 2025 Simone Caronni <negativo17@gmail.com> - 3:590.44.01-2
- Rebuild for updated symbols.

* Fri Dec 05 2025 Simone Caronni <negativo17@gmail.com> - 3:590.44.01-1
- Update to 590.44.01.

* Fri Nov 07 2025 Simone Caronni <negativo17@gmail.com> - 3:580.105.08-1
- Update to 580.105.08.

* Wed Oct 01 2025 Simone Caronni <negativo17@gmail.com> - 3:580.95.05-1
- Update to 580.95.05.

* Thu Sep 11 2025 Simone Caronni <negativo17@gmail.com> - 3:580.82.09-1
- Update to 580.82.09.

* Mon Sep 01 2025 Simone Caronni <negativo17@gmail.com> - 3:580.82.07-1
- Update to 580.82.07.

* Thu Aug 14 2025 Simone Caronni <negativo17@gmail.com> - 3:580.76.05-1
- Update to 580.76.05.

* Tue Aug 05 2025 Simone Caronni <negativo17@gmail.com> - 3:580.65.06-1
- Update to 580.65.06.

* Wed Jul 23 2025 Simone Caronni <negativo17@gmail.com> - 3:575.64.05-1
- Update to 575.64.05.

* Tue Jul 01 2025 Simone Caronni <negativo17@gmail.com> - 3:575.64.03-1
- Update to 575.64.03.

* Wed Jun 18 2025 Simone Caronni <negativo17@gmail.com> - 3:575.64-1
- Update to 575.64.

* Thu May 29 2025 Simone Caronni <negativo17@gmail.com> - 3:575.57.08-1
- Update to 575.57.08.

* Tue May 20 2025 Simone Caronni <negativo17@gmail.com> - 3:575.51.02-1
- Update to 575.51.02.

* Tue May 20 2025 Simone Caronni <negativo17@gmail.com> - 3:570.153.02-1
- Update to 570.153.02.

* Tue Apr 22 2025 Simone Caronni <negativo17@gmail.com> - 3:570.144-1
- Update to 570.144.

* Sat Apr 12 2025 Simone Caronni <negativo17@gmail.com> - 3:570.133.07-2
- Convert EXTRA_CFLAGS to ccflags-y for kernel 6.15 and add -std=gnu17 to fix
  compilation on Fedora 42's 6.14.1 kernel.
- Fix compilation on el10.
- Do not look for hostname and whoami binaries while building.
- Enable parallel building.

* Wed Mar 19 2025 Simone Caronni <negativo17@gmail.com> - 3:570.133.07-1
- Update to 570.133.07.

* Wed Mar 12 2025 Simone Caronni <negativo17@gmail.com> - 3:570.124.04-2
- Drop compress macro and just add a step during install.

* Fri Feb 28 2025 Simone Caronni <negativo17@gmail.com> - 3:570.124.04-1
- Update to 570.124.04.

* Fri Jan 31 2025 Simone Caronni <negativo17@gmail.com> - 3:570.86.16-1
- Update to 570.86.16.

* Mon Jan 27 2025 Simone Caronni <negativo17@gmail.com> - 3:570.86.15-1
- Update to 570.86.15.
- Switch to open modules, required for Blackwell.

* Mon Dec 09 2024 Simone Caronni <negativo17@gmail.com> - 3:565.77-1
- Update to 565.77.
- Rename source package from nvidia-kmod to kmod-nvidia, the former is now used
  for the akmods variant.
- Use /usr/lib/modules for installing kernel modules and not /lib/modules.

* Sat Oct 26 2024 Simone Caronni <negativo17@gmail.com> - 3:565.57.01-1
- Update to 565.57.01.

* Wed Sep 04 2024 Simone Caronni <negativo17@gmail.com> - 3:560.35.03-1
- Update to 560.35.03.

* Tue Jul 02 2024 Simone Caronni <negativo17@gmail.com> - 3:555.58.02-1
- Update to 555.58.02.

* Fri Jun 28 2024 Simone Caronni <negativo17@gmail.com> - 3:555.58-1
- Update to 555.58.

* Wed Jun 05 2024 Simone Caronni <negativo17@gmail.com> - 3:550.90.07-1
- Update to 550.90.07.

* Fri Apr 26 2024 Simone Caronni <negativo17@gmail.com> - 3:550.78-1
- Update to 550.78.

* Thu Apr 18 2024 Simone Caronni <negativo17@gmail.com> - 3:550.76-1
- Update to 550.76.

* Sun Mar 24 2024 Simone Caronni <negativo17@gmail.com> - 3:550.67-1
- Update to 550.67.

* Sat Mar 09 2024 Simone Caronni <negativo17@gmail.com> - 3:550.54.14-2
- Enable aarch64.

* Sun Mar 03 2024 Simone Caronni <negativo17@gmail.com> - 3:550.54.14-1
- Update to 550.54.14.
