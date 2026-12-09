import 'dart:async';
import 'dart:math' as math;
import 'dart:typed_data';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/foundation.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_facebook_auth/flutter_facebook_auth.dart';
import 'package:image_picker/image_picker.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import 'firebase_options.dart';
import 'local_store_settings.dart';
import 'perfume_services.dart';

const String adminEmail = 'kahmle47@gmail.com';
const String _appName = 'حسين رعد براند';
const String _instagramUrl =
    'https://www.instagram.com/ham.b30?dmpr=bGVyMHRlbGk0eDlm';
const Color _gold = Color(0xFFD8B45A);
const Color _surface = Color(0xFF171717);
const Color _walnut = Color(0xFF6F4E37);
const Color _walnutDark = Color(0xFF35241C);

void main() {
  runApp(const PerfumeStoreApp());
}

Future<FirebaseAuth> _adminAuth() async {
  if (Firebase.apps.isEmpty) {
    await Firebase.initializeApp(
      options: DefaultFirebaseOptions.currentPlatform,
    );
  }
  return FirebaseAuth.instance;
}

class PerfumeStoreApp extends StatefulWidget {
  const PerfumeStoreApp({super.key});

  @override
  State<PerfumeStoreApp> createState() => _PerfumeStoreAppState();
}

class _PerfumeStoreAppState extends State<PerfumeStoreApp> {
  final LocalStoreSettings _settings = LocalStoreSettings.instance;
  late Future<void> _settingsReady;
  late Future<FirebaseApp> _firebaseInitialization;

  @override
  void initState() {
    super.initState();
    _settingsReady = _settings.load();
    _firebaseInitialization = Firebase.apps.isEmpty
        ? Firebase.initializeApp(
            options: DefaultFirebaseOptions.currentPlatform,
          )
        : Future<FirebaseApp>.value(Firebase.app());
  }

  void _retrySettingsLoad() {
    setState(() => _settingsReady = _settings.load());
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<void>(
      future: _settingsReady,
      builder: (context, snapshot) {
        if (snapshot.connectionState != ConnectionState.done) {
          return const MaterialApp(home: _LoadingScreen());
        }
        if (snapshot.hasError) {
          return MaterialApp(
            home: _LocalSettingsError(
              error: snapshot.error,
              onRetry: _retrySettingsLoad,
            ),
          );
        }
        return FutureBuilder<FirebaseApp>(
          future: _firebaseInitialization,
          builder: (context, firebaseSnapshot) {
            if (firebaseSnapshot.connectionState != ConnectionState.done) {
              return const MaterialApp(home: _LoadingScreen());
            }
            return AnimatedBuilder(
              animation: _settings,
              builder: (context, _) => MaterialApp(
                debugShowCheckedModeBanner: false,
                title: _appName,
                theme: ThemeData(
                  useMaterial3: true,
                  brightness: Brightness.dark,
                  scaffoldBackgroundColor: const Color(0xFF0D0D0D),
                  colorScheme: ColorScheme.fromSeed(
                    seedColor: _gold,
                    brightness: Brightness.dark,
                    surface: _surface,
                  ),
                  appBarTheme: const AppBarTheme(
                    backgroundColor: Color(0xFF0D0D0D),
                    foregroundColor: Colors.white,
                    centerTitle: false,
                  ),
                ),
                home: StoreShell(
                  firebaseReady: firebaseSnapshot.hasData,
                  firebaseError: firebaseSnapshot.error,
                ),
              ),
            );
          },
        );
      },
    );
  }
}

class _ReleaseStatus {
  const _ReleaseStatus({
    required this.installedVersion,
    required this.minimumVersion,
    required this.latestVersion,
    required this.downloadUrl,
    required this.releaseNotes,
  });

  final String installedVersion;
  final String minimumVersion;
  final String latestVersion;
  final String downloadUrl;
  final String releaseNotes;
}

class _UpdateRequiredScreen extends StatelessWidget {
  const _UpdateRequiredScreen({required this.release});

  final _ReleaseStatus release;

  Future<void> _openUpdate(BuildContext context) async {
    final Uri? uri = Uri.tryParse(release.downloadUrl);
    if (uri == null || uri.scheme != 'https' || uri.host.isEmpty) {
      _showMessage(context, 'رابط التحديث غير صالح. تواصل مع الإدارة.');
      return;
    }
    try {
      final bool opened = await launchUrl(
        uri,
        mode: LaunchMode.externalApplication,
      );
      if (!opened && context.mounted) {
        _showMessage(context, 'تعذر فتح رابط التحديث.');
      }
    } catch (error) {
      if (context.mounted) _showMessage(context, 'تعذر فتح التحديث: $error');
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 460),
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.system_update_alt, size: 72, color: _gold),
              const SizedBox(height: 18),
              const Text(
                'يلزم تحديث التطبيق',
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 12),
              Text(
                'إصدارك الحالي ${release.installedVersion} لم يعد مدعومًا. '
                'حدّث إلى ${release.latestVersion} للمتابعة.',
                textAlign: TextAlign.center,
                style: const TextStyle(color: Colors.white70, height: 1.6),
              ),
              if (release.releaseNotes.isNotEmpty) ...[
                const SizedBox(height: 12),
                Text(release.releaseNotes, textAlign: TextAlign.center),
              ],
              const SizedBox(height: 22),
              FilledButton.icon(
                onPressed: release.downloadUrl.isEmpty
                    ? null
                    : () => _openUpdate(context),
                icon: const Icon(Icons.download),
                label: const Text('تنزيل التحديث'),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

class StoreShell extends StatefulWidget {
  const StoreShell({
    required this.firebaseReady,
    this.firebaseError,
    super.key,
  });

  final bool firebaseReady;
  final Object? firebaseError;

  @override
  State<StoreShell> createState() => _StoreShellState();
}

class _StoreShellState extends State<StoreShell> {
  int _selectedIndex = 0;
  StreamSubscription<RemoteMessage>? _foregroundMessages;
  StreamSubscription<RemoteMessage>? _openedMessages;

  @override
  void initState() {
    super.initState();
    if (widget.firebaseReady) {
      _foregroundMessages = FirebaseMessaging.onMessage.listen(
        _handleForegroundMessage,
      );
      _openedMessages = FirebaseMessaging.onMessageOpenedApp.listen(
        _handleForegroundMessage,
      );
    }
  }

  Future<void> _handleForegroundMessage(RemoteMessage message) async {
    if (!mounted) return;
    if (message.data['type'] == 'app_update') {
      try {
        final PackageInfo package = await PackageInfo.fromPlatform();
        final String minimumVersion =
            message.data['minimumVersion'] as String? ??
            message.data['latestVersion'] as String? ??
            '';
        if (_isValidVersion(minimumVersion) &&
            _compareVersions(package.version, minimumVersion) < 0) {
          final _ReleaseStatus release = _ReleaseStatus(
            installedVersion: package.version,
            minimumVersion: minimumVersion,
            latestVersion:
                message.data['latestVersion'] as String? ?? minimumVersion,
            downloadUrl: message.data['downloadUrl'] as String? ?? '',
            releaseNotes: message.data['releaseNotes'] as String? ?? '',
          );
          if (!mounted) return;
          await Navigator.of(context).pushAndRemoveUntil<void>(
            MaterialPageRoute<void>(
              builder: (context) => _UpdateRequiredScreen(release: release),
            ),
            (route) => false,
          );
          return;
        }
      } catch (error) {
        if (mounted) {
          _showMessage(context, 'تعذر التحقق من التحديث: $error');
        }
        return;
      }
    }

    if (!mounted) return;
    final RemoteNotification? notification = message.notification;
    final String title = notification?.title ?? 'إشعار من حسين رعد براند';
    final String body = notification?.body ?? '';
    _showMessage(context, '$title${body.isEmpty ? '' : '\n$body'}');
  }

  @override
  void dispose() {
    _foregroundMessages?.cancel();
    _openedMessages?.cancel();
    super.dispose();
  }

  bool _isAdmin(User? user) =>
      user?.emailVerified == true &&
      user?.email?.toLowerCase() == adminEmail.toLowerCase();

  void _openNotifications() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (context) =>
            NotificationsScreen(firebaseReady: widget.firebaseReady),
      ),
    );
  }

  void _openAdmin() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (context) =>
            AdminDashboard(firebaseReady: widget.firebaseReady),
      ),
    );
  }

  Future<void> _openAdminShortcut() async {
    if (!widget.firebaseReady) {
      _showMessage(context, 'دخول المدير يتطلب اتصال Firebase.');
      return;
    }

    final TextEditingController passwordController = TextEditingController();
    bool isBusy = false;
    String? errorMessage;
    final bool? authenticated = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) {
          Future<void> authenticate() async {
            if (passwordController.text.isEmpty) {
              setDialogState(() => errorMessage = 'أدخل كلمة مرور المدير.');
              return;
            }

            setDialogState(() {
              isBusy = true;
              errorMessage = null;
            });
            try {
              final FirebaseAuth auth = await _adminAuth();
              final UserCredential credential = await auth
                  .signInWithEmailAndPassword(
                    email: adminEmail,
                    password: passwordController.text,
                  );
              await credential.user?.reload();
              final User? user = auth.currentUser;
              if (user?.email?.toLowerCase() != adminEmail.toLowerCase() ||
                  user?.emailVerified != true) {
                await auth.signOut();
                throw StateError(
                  'يلزم حساب مدير مؤكد للوصول إلى لوحة الإدارة.',
                );
              }
              if (dialogContext.mounted) {
                Navigator.of(dialogContext).pop(true);
              }
            } on FirebaseAuthException catch (error) {
              if (dialogContext.mounted) {
                setDialogState(() => errorMessage = _authError(error));
              }
            } catch (error) {
              if (dialogContext.mounted) {
                setDialogState(
                  () => errorMessage = 'تعذر التحقق من حساب المدير: $error',
                );
              }
            } finally {
              if (dialogContext.mounted) {
                setDialogState(() => isBusy = false);
              }
            }
          }

          return AlertDialog(
            title: const Text('دخول المدير'),
            content: TextField(
              controller: passwordController,
              autofocus: true,
              obscureText: true,
              textInputAction: TextInputAction.done,
              onSubmitted: (_) {
                if (!isBusy) authenticate();
              },
              decoration: InputDecoration(
                labelText: 'كلمة مرور المدير',
                errorText: errorMessage,
              ),
            ),
            actions: [
              TextButton(
                onPressed: isBusy
                    ? null
                    : () => Navigator.of(dialogContext).pop(false),
                child: const Text('إلغاء'),
              ),
              FilledButton(
                onPressed: isBusy ? null : authenticate,
                child: isBusy
                    ? const SizedBox.square(
                        dimension: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('متابعة'),
              ),
            ],
          );
        },
      ),
    );
    passwordController.dispose();

    if (authenticated == true && mounted) _openAdmin();
  }

  @override
  Widget build(BuildContext context) {
    if (!widget.firebaseReady) {
      return _buildScaffold(null);
    }

    return StreamBuilder<User?>(
      stream: FirebaseAuth.instance.authStateChanges(),
      builder: (context, snapshot) => _buildScaffold(snapshot.data),
    );
  }

  Widget _buildScaffold(User? user) {
    final bool isAdmin = widget.firebaseReady && _isAdmin(user);
    final List<Widget> pages = [
      StoreHomePage(firebaseReady: widget.firebaseReady),
      CatalogPage(firebaseReady: widget.firebaseReady),
      const ChatPage(),
      AccountPage(
        user: user,
        firebaseReady: widget.firebaseReady,
        firebaseError: widget.firebaseError,
      ),
    ];

    return Scaffold(
      appBar: AppBar(
        leadingWidth: 58,
        leading: Builder(
          builder: (context) => IconButton(
            tooltip: 'القائمة',
            onPressed: () => Scaffold.of(context).openDrawer(),
            icon: Container(
              width: 38,
              height: 38,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: _gold.withValues(alpha: 0.65)),
              ),
              child: const _FourLineMenuIcon(),
            ),
          ),
        ),
        title: Row(
          children: [
            GestureDetector(
              onLongPress: _openAdminShortcut,
              child: const _PerfumeLogo(size: 38),
            ),
            const SizedBox(width: 9),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text(
                    _appName,
                    style: TextStyle(fontWeight: FontWeight.w800, fontSize: 18),
                  ),
                  const Text(
                    'اختيارك للعطر الذي يشبهك',
                    style: TextStyle(color: Colors.white60, fontSize: 11),
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          if (isAdmin)
            IconButton(
              tooltip: 'لوحة الإدارة',
              onPressed: _openAdmin,
              icon: const Icon(Icons.admin_panel_settings_outlined),
            ),
          IconButton(
            tooltip: 'الإشعارات',
            onPressed: _openNotifications,
            icon: const Icon(Icons.notifications_none_rounded),
          ),
        ],
      ),
      drawer: Drawer(
        child: SafeArea(
          child: Column(
            children: [
              Container(
                width: double.infinity,
                padding: const EdgeInsets.fromLTRB(20, 28, 20, 22),
                decoration: const BoxDecoration(
                  gradient: LinearGradient(
                    colors: [Color(0xFF3A2D12), _surface],
                    begin: Alignment.topRight,
                    end: Alignment.bottomLeft,
                  ),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const _PerfumeLogo(size: 58),
                    SizedBox(height: 10),
                    Text(
                      _appName,
                      style: TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    Text(
                      'القائمة الرئيسية',
                      style: TextStyle(color: Colors.white60, fontSize: 12),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: ListView(
                  padding: EdgeInsets.zero,
                  children: [
                    ListTile(
                      leading: const Icon(Icons.storefront_outlined),
                      title: const Text('الرئيسية'),
                      onTap: () {
                        Navigator.pop(context);
                        setState(() => _selectedIndex = 0);
                      },
                    ),
                    ListTile(
                      leading: const Icon(Icons.grid_view_rounded),
                      title: const Text('العطور والأسعار'),
                      onTap: () {
                        Navigator.pop(context);
                        setState(() => _selectedIndex = 1);
                      },
                    ),
                    ListTile(
                      leading: const Icon(Icons.chat_bubble_outline),
                      title: const Text('المحادثة'),
                      onTap: () {
                        Navigator.pop(context);
                        setState(() => _selectedIndex = 2);
                      },
                    ),
                    ListTile(
                      leading: const Icon(Icons.notifications_none),
                      title: const Text('الإشعارات'),
                      onTap: () {
                        Navigator.pop(context);
                        _openNotifications();
                      },
                    ),
                    ListTile(
                      leading: const Icon(Icons.person_outline),
                      title: const Text('حسابي'),
                      onTap: () {
                        Navigator.pop(context);
                        setState(() => _selectedIndex = 3);
                      },
                    ),
                    if (isAdmin)
                      ListTile(
                        leading: const Icon(
                          Icons.admin_panel_settings_outlined,
                          color: _gold,
                        ),
                        title: const Text('لوحة المدير'),
                        onTap: () {
                          Navigator.pop(context);
                          _openAdmin();
                        },
                      ),
                    const Divider(),
                    ListTile(
                      leading: const Icon(Icons.settings_outlined),
                      title: const Text('الإعدادات والمطور'),
                      onTap: () {
                        Navigator.pop(context);
                        Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (context) => const SettingsScreen(),
                          ),
                        );
                      },
                    ),
                  ],
                ),
              ),
              const Padding(
                padding: EdgeInsets.all(16),
                child: Text(
                  'حسين رعد براند',
                  style: TextStyle(color: Colors.white38, fontSize: 11),
                ),
              ),
            ],
          ),
        ),
      ),
      body: Column(
        children: [
          if (!widget.firebaseReady) _DemoNotice(error: widget.firebaseError),
          Expanded(
            child: IndexedStack(index: _selectedIndex, children: pages),
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _selectedIndex,
        onDestinationSelected: (index) {
          if (index == 4) {
            _openExternalLink(context, Uri.parse(_instagramUrl));
            return;
          }
          setState(() => _selectedIndex = index);
        },
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.storefront_outlined),
            selectedIcon: Icon(Icons.storefront),
            label: 'الرئيسية',
          ),
          NavigationDestination(
            icon: Icon(Icons.grid_view_rounded),
            label: 'العطور',
          ),
          NavigationDestination(
            icon: Icon(Icons.chat_bubble_outline),
            label: 'المحادثة',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            label: 'حسابي',
          ),
          NavigationDestination(
            icon: Icon(Icons.camera_alt_outlined),
            label: 'إنستغرام',
          ),
        ],
      ),
    );
  }
}

class _PerfumeLogo extends StatelessWidget {
  const _PerfumeLogo({required this.size});

  final double size;

  @override
  Widget build(BuildContext context) => Container(
    width: size,
    height: size,
    decoration: BoxDecoration(
      shape: BoxShape.circle,
      gradient: const LinearGradient(
        colors: [Color(0xFFFFE59A), _gold, Color(0xFF9A741F)],
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
      ),
      border: Border.all(
        color: const Color(0xFFFFE59A),
        width: size >= 50 ? 2 : 1,
      ),
      boxShadow: [
        BoxShadow(
          color: _gold.withValues(alpha: 0.28),
          blurRadius: size * 0.18,
          spreadRadius: 1,
        ),
      ],
    ),
    child: Stack(
      alignment: Alignment.center,
      children: [
        Positioned(
          top: size * 0.19,
          child: Container(
            width: size * 0.2,
            height: size * 0.11,
            decoration: BoxDecoration(
              color: const Color(0xFF171717),
              borderRadius: BorderRadius.circular(size * 0.035),
              border: Border.all(color: const Color(0xFFFFE59A), width: 1),
            ),
          ),
        ),
        Positioned(
          top: size * 0.3,
          child: Container(
            width: size * 0.15,
            height: size * 0.12,
            decoration: BoxDecoration(
              color: Color(0xFF171717),
              border: Border.all(color: _gold, width: 1),
            ),
          ),
        ),
        Positioned(
          top: size * 0.4,
          child: Container(
            width: size * 0.48,
            height: size * 0.4,
            decoration: BoxDecoration(
              color: const Color(0xFF211A0D),
              borderRadius: BorderRadius.circular(size * 0.1),
              border: Border.all(color: const Color(0xFFFFE59A), width: 1.3),
              boxShadow: [
                BoxShadow(
                  color: _gold.withValues(alpha: 0.18),
                  blurRadius: size * 0.08,
                ),
              ],
            ),
          ),
        ),
        Positioned(
          top: size * 0.53,
          child: Container(
            width: size * 0.32,
            height: size * 0.11,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: _gold,
              borderRadius: BorderRadius.circular(size * 0.025),
            ),
            child: size >= 70
                ? Text(
                    'عطر',
                    style: TextStyle(
                      color: const Color(0xFF171717),
                      fontSize: size * 0.09,
                      fontWeight: FontWeight.bold,
                    ),
                  )
                : null,
          ),
        ),
        Positioned(
          top: size * 0.22,
          right: size * 0.22,
          child: Icon(
            Icons.auto_awesome_rounded,
            color: const Color(0xFFFFE59A),
            size: size * 0.14,
          ),
        ),
      ],
    ),
  );
}

class _FourLineMenuIcon extends StatelessWidget {
  const _FourLineMenuIcon();

  @override
  Widget build(BuildContext context) => const Column(
    mainAxisAlignment: MainAxisAlignment.center,
    mainAxisSize: MainAxisSize.min,
    children: [
      _MenuLine(),
      SizedBox(height: 3),
      _MenuLine(),
      SizedBox(height: 3),
      _MenuLine(),
      SizedBox(height: 3),
      _MenuLine(),
    ],
  );
}

class _MenuLine extends StatelessWidget {
  const _MenuLine();

  @override
  Widget build(BuildContext context) => Container(
    width: 18,
    height: 2,
    decoration: BoxDecoration(
      color: _gold,
      borderRadius: BorderRadius.circular(2),
    ),
  );
}

class _DemoNotice extends StatelessWidget {
  const _DemoNotice({this.error});

  final Object? error;

  @override
  Widget build(BuildContext context) => Material(
    color: const Color(0xFF332B19),
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 9),
      child: Row(
        children: [
          const Icon(Icons.info_outline, color: _gold, size: 18),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              error == null
                  ? 'وضع تجريبي: بيانات المتجر غير متصلة بالخادم.'
                  : 'تعذر تهيئة Firebase: $error',
              style: const TextStyle(fontSize: 12, color: Colors.white),
            ),
          ),
        ],
      ),
    ),
  );
}

class _LoadingScreen extends StatelessWidget {
  const _LoadingScreen();

  @override
  Widget build(BuildContext context) => const Scaffold(
    body: Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          CircularProgressIndicator(color: _gold),
          SizedBox(height: 16),
          Text('جاري تجهيز المتجر...'),
        ],
      ),
    ),
  );
}

class _LocalSettingsError extends StatelessWidget {
  const _LocalSettingsError({required this.error, required this.onRetry});

  final Object? error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.error_outline, color: Colors.redAccent, size: 48),
            const SizedBox(height: 12),
            Text('تعذر تحميل إعدادات الجهاز: $error'),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh),
              label: const Text('إعادة المحاولة'),
            ),
          ],
        ),
      ),
    ),
  );
}

class StoreHomePage extends StatelessWidget {
  const StoreHomePage({required this.firebaseReady, super.key});

  final bool firebaseReady;

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.fromLTRB(16, 8, 16, 28),
    children: [
      _WelcomeBanner(firebaseReady: firebaseReady),
      const SizedBox(height: 24),
      _SectionHeading(title: 'إعلاناتنا', subtitle: 'أحدث العروض والاختيارات'),
      const SizedBox(height: 12),
      _BannerCarousel(firebaseReady: firebaseReady),
      const SizedBox(height: 25),
      _SectionHeading(
        title: 'الأكثر طلبًا',
        subtitle: 'عطور مختارة بعناية',
        trailing: TextButton(
          onPressed: () => Navigator.of(context).push(
            MaterialPageRoute<void>(
              builder: (context) => _CatalogRoute(firebaseReady: firebaseReady),
            ),
          ),
          child: const Text('عرض الكل'),
        ),
      ),
      const SizedBox(height: 12),
      _ProductStrip(firebaseReady: firebaseReady),
      const SizedBox(height: 25),
      if (firebaseReady) _LatestPosts(),
    ],
  );
}

class _WelcomeBanner extends StatelessWidget {
  const _WelcomeBanner({required this.firebaseReady});

  final bool firebaseReady;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(22),
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(24),
      gradient: const LinearGradient(
        colors: [Color(0xFF3A2D12), Color(0xFF1D1911), Color(0xFF171717)],
        begin: Alignment.topRight,
        end: Alignment.bottomLeft,
      ),
      border: Border.all(color: _gold.withValues(alpha: 0.25)),
    ),
    child: Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'عطر يترك أثرًا',
                style: TextStyle(fontSize: 23, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              const Text(
                'اكتشف مجموعتنا المميزة من العطور الشرقية والفاخرة.',
                style: TextStyle(color: Colors.white70, height: 1.6),
              ),
              const SizedBox(height: 14),
              FilledButton(
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (context) =>
                        _CatalogRoute(firebaseReady: firebaseReady),
                  ),
                ),
                style: FilledButton.styleFrom(
                  backgroundColor: _gold,
                  foregroundColor: Colors.black,
                ),
                child: const Text('تسوّق الآن'),
              ),
            ],
          ),
        ),
        const SizedBox(width: 8),
        const _PerfumeLogo(size: 82),
      ],
    ),
  );
}

class _SectionHeading extends StatelessWidget {
  const _SectionHeading({
    required this.title,
    required this.subtitle,
    this.trailing,
  });

  final String title;
  final String subtitle;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.center,
    children: [
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: const TextStyle(fontSize: 19, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 3),
            Text(
              subtitle,
              style: const TextStyle(color: Colors.white54, fontSize: 12),
            ),
          ],
        ),
      ),
      ?trailing,
    ],
  );
}

class _BannerCarousel extends StatelessWidget {
  const _BannerCarousel({required this.firebaseReady});

  final bool firebaseReady;

  @override
  Widget build(BuildContext context) {
    if (!firebaseReady) return _buildBanners(const []);
    return StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
      stream: PerfumeServices.banners(),
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return _InlineError(
            message: 'تعذر تحميل الإعلانات: ${snapshot.error}',
          );
        }
        final banners =
            snapshot.data?.docs
                .map((document) => document.data())
                .take(6)
                .toList() ??
            const <Map<String, dynamic>>[];
        return _buildBanners(banners);
      },
    );
  }

  Widget _buildBanners(List<Map<String, dynamic>> banners) => SizedBox(
    height: 154,
    child: ListView.separated(
      scrollDirection: Axis.horizontal,
      itemCount: 6,
      separatorBuilder: (context, index) => const SizedBox(width: 12),
      itemBuilder: (context, index) {
        final Map<String, dynamic>? banner = index < banners.length
            ? banners[index]
            : null;
        return _AdCard(imageUrl: banner?['imageUrl'] as String?, index: index);
      },
    ),
  );
}

class _AdCard extends StatelessWidget {
  const _AdCard({required this.imageUrl, required this.index});

  final String? imageUrl;
  final int index;

  @override
  Widget build(BuildContext context) => Container(
    width: 265,
    clipBehavior: Clip.antiAlias,
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(18),
      color: _surface,
      border: Border.all(color: _walnut.withValues(alpha: 0.7)),
    ),
    child: imageUrl == null || imageUrl!.isEmpty
        ? DecoratedBox(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [_walnut, _walnutDark],
                begin: Alignment.topRight,
                end: Alignment.bottomLeft,
              ),
            ),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(Icons.add_photo_alternate_outlined, color: _gold),
                const SizedBox(height: 8),
                Text(
                  'مساحة إعلانية ${index + 1}',
                  style: const TextStyle(color: Colors.white70),
                ),
              ],
            ),
          )
        : Stack(
            fit: StackFit.expand,
            children: [
              Image.network(
                imageUrl!,
                fit: BoxFit.cover,
                errorBuilder: (context, error, stackTrace) => const Center(
                  child: Icon(Icons.broken_image_outlined, color: _walnut),
                ),
              ),
              Align(
                alignment: Alignment.bottomCenter,
                child: Container(
                  height: 44,
                  decoration: const BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [Colors.transparent, _walnutDark],
                    ),
                  ),
                ),
              ),
            ],
          ),
  );
}

class _ProductStrip extends StatelessWidget {
  const _ProductStrip({required this.firebaseReady});

  final bool firebaseReady;

  @override
  Widget build(BuildContext context) {
    if (!firebaseReady) return _buildProducts(_demoProducts);
    return StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
      stream: PerfumeServices.products(),
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return _InlineError(message: 'تعذر تحميل العطور: ${snapshot.error}');
        }
        final products =
            snapshot.data?.docs.map((document) => document.data()).toList() ??
            _demoProducts;
        return _buildProducts(products);
      },
    );
  }

  Widget _buildProducts(List<Map<String, dynamic>> products) {
    if (products.isEmpty) {
      return const _EmptyState(
        icon: Icons.inventory_2_outlined,
        message: 'ستظهر العطور هنا بعد إضافتها.',
      );
    }
    return SizedBox(
      height: 244,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        itemCount: math.min(products.length, 6),
        separatorBuilder: (context, index) => const SizedBox(width: 12),
        itemBuilder: (context, index) =>
            SizedBox(width: 174, child: ProductCard(product: products[index])),
      ),
    );
  }
}

class _LatestPosts extends StatelessWidget {
  @override
  Widget build(
    BuildContext context,
  ) => StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
    stream: PerfumeServices.posts(),
    builder: (context, snapshot) {
      if (snapshot.hasError) {
        return _InlineError(message: 'تعذر تحميل المنشورات: ${snapshot.error}');
      }
      final posts = snapshot.data?.docs ?? [];
      if (posts.isEmpty) return const SizedBox.shrink();
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const _SectionHeading(
            title: 'آخر المنشورات',
            subtitle: 'أخبار وعروض المتجر',
          ),
          const SizedBox(height: 10),
          ...posts.take(4).map((document) => _PostCard(post: document.data())),
        ],
      );
    },
  );
}

class _PostCard extends StatelessWidget {
  const _PostCard({required this.post});

  final Map<String, dynamic> post;

  @override
  Widget build(BuildContext context) => Card(
    color: _surface,
    margin: const EdgeInsets.only(bottom: 10),
    clipBehavior: Clip.antiAlias,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(16),
      side: BorderSide(color: _walnut.withValues(alpha: 0.75)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          height: 190,
          child: Stack(
            fit: StackFit.expand,
            children: [
              _PerfumeImage(
                imageUrl: post['imageUrl'] as String?,
                placeholderIcon: Icons.local_florist_outlined,
              ),
              Align(
                alignment: Alignment.bottomCenter,
                child: Container(
                  height: 42,
                  decoration: const BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [Colors.transparent, _walnutDark],
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                post['title'] as String? ?? 'منشور جديد',
                style: const TextStyle(fontWeight: FontWeight.bold),
              ),
              if ((post['body'] as String? ?? '').isNotEmpty) ...[
                const SizedBox(height: 6),
                Text(post['body'] as String),
              ],
            ],
          ),
        ),
      ],
    ),
  );
}

class _PerfumeImage extends StatelessWidget {
  const _PerfumeImage({
    required this.imageUrl,
    required this.placeholderIcon,
    this.fit = BoxFit.cover,
  });

  final String? imageUrl;
  final IconData placeholderIcon;
  final BoxFit fit;

  Widget _placeholder() => DecoratedBox(
    decoration: const BoxDecoration(
      gradient: LinearGradient(
        colors: [_walnut, _walnutDark],
        begin: Alignment.topRight,
        end: Alignment.bottomLeft,
      ),
    ),
    child: Center(
      child: Icon(placeholderIcon, size: 44, color: _gold),
    ),
  );

  @override
  Widget build(BuildContext context) {
    final url = imageUrl?.trim();
    if (url == null || url.isEmpty) return _placeholder();
    return Image.network(
      url,
      fit: fit,
      errorBuilder: (context, error, stackTrace) => _placeholder(),
    );
  }
}

class CatalogPage extends StatelessWidget {
  const CatalogPage({required this.firebaseReady, super.key});

  final bool firebaseReady;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.all(16),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _SectionHeading(
          title: 'مجموعة العطور',
          subtitle: 'اختر عطرك واطلبه مباشرة',
        ),
        const SizedBox(height: 16),
        Expanded(
          child: firebaseReady
              ? StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
                  stream: PerfumeServices.products(),
                  builder: (context, snapshot) {
                    if (snapshot.hasError) {
                      return _InlineError(
                        message: 'تعذر تحميل العطور: ${snapshot.error}',
                      );
                    }
                    return _ProductGrid(
                      products:
                          snapshot.data?.docs
                              .map((document) => document.data())
                              .toList() ??
                          _demoProducts,
                    );
                  },
                )
              : _ProductGrid(products: _demoProducts),
        ),
      ],
    ),
  );
}

class _CatalogRoute extends StatelessWidget {
  const _CatalogRoute({required this.firebaseReady});

  final bool firebaseReady;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('كل العطور')),
    body: CatalogPage(firebaseReady: firebaseReady),
  );
}

class _ProductGrid extends StatelessWidget {
  const _ProductGrid({required this.products});

  final List<Map<String, dynamic>> products;

  @override
  Widget build(BuildContext context) {
    if (products.isEmpty) {
      return const _EmptyState(
        icon: Icons.spa_outlined,
        message: 'لا توجد عطور منشورة حاليًا.',
      );
    }
    return LayoutBuilder(
      builder: (context, constraints) {
        final int columns = constraints.maxWidth > 700 ? 3 : 2;
        return GridView.builder(
          itemCount: products.length,
          gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: columns,
            mainAxisSpacing: 12,
            crossAxisSpacing: 12,
            childAspectRatio: 0.68,
          ),
          itemBuilder: (context, index) =>
              ProductCard(product: products[index]),
        );
      },
    );
  }
}

class ProductCard extends StatelessWidget {
  const ProductCard({required this.product, super.key});

  final Map<String, dynamic> product;

  @override
  Widget build(BuildContext context) {
    final String name = product['name'] as String? ?? 'عطر مميز';
    final String description = product['description'] as String? ?? '';
    final String? imageUrl = product['imageUrl'] as String?;
    final int price = _asInt(product['price']);

    return Card(
      margin: EdgeInsets.zero,
      color: _surface,
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(
            child: _PerfumeImage(
              imageUrl: imageUrl,
              placeholderIcon: Icons.spa_outlined,
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(11, 10, 11, 9),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontWeight: FontWeight.bold),
                ),
                if (description.isNotEmpty) ...[
                  const SizedBox(height: 3),
                  Text(
                    description,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 11, color: Colors.white54),
                  ),
                ],
                const SizedBox(height: 6),
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${_formatPrice(price)} د.ع',
                        style: const TextStyle(
                          color: _gold,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                    IconButton.filledTonal(
                      tooltip: 'اطلب عبر واتساب',
                      visualDensity: VisualDensity.compact,
                      onPressed: () =>
                          _orderOnWhatsApp(context, name: name, price: price),
                      icon: const Icon(Icons.shopping_bag_outlined, size: 18),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class ChatPage extends StatefulWidget {
  const ChatPage({super.key});

  @override
  State<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends State<ChatPage> {
  final TextEditingController _controller = TextEditingController();
  final List<_ChatMessage> _messages = [
    const _ChatMessage(
      text: 'أهلًا بك في حسين رعد براند. كيف أستطيع مساعدتك؟',
      fromBot: true,
    ),
  ];

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _sendMessage() {
    final String text = _controller.text.trim();
    if (text.isEmpty) return;
    setState(() {
      _messages.add(_ChatMessage(text: text, fromBot: false));
      _controller.clear();
    });
    Future<void>.delayed(const Duration(milliseconds: 350), () {
      if (!mounted) return;
      setState(() {
        _messages.add(_ChatMessage(text: _demoReply(text), fromBot: true));
      });
    });
  }

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Container(
        width: double.infinity,
        color: const Color(0xFF241F14),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
        child: const Text(
          'مساعد تجريبي يعمل محليًا — ليس مرتبطًا بخدمة ذكاء اصطناعي.',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 11, color: _gold),
        ),
      ),
      Expanded(
        child: ListView.builder(
          padding: const EdgeInsets.all(16),
          itemCount: _messages.length,
          itemBuilder: (context, index) {
            final _ChatMessage message = _messages[index];
            return Align(
              alignment: message.fromBot
                  ? AlignmentDirectional.centerStart
                  : AlignmentDirectional.centerEnd,
              child: Container(
                constraints: const BoxConstraints(maxWidth: 300),
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: message.fromBot ? _surface : const Color(0xFF3B301A),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Text(message.text),
              ),
            );
          },
        ),
      ),
      Padding(
        padding: const EdgeInsets.fromLTRB(12, 4, 12, 12),
        child: Column(
          children: [
            OutlinedButton.icon(
              onPressed: () =>
                  _openWhatsApp(context, 'مرحبًا، أريد الاستفسار عن طلب عطور.'),
              icon: const Icon(Icons.support_agent),
              label: const Text(
                'حجز الطلب والتواصل مع الوكيل: +964 783 012 0286',
              ),
            ),
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    textInputAction: TextInputAction.send,
                    onSubmitted: (_) => _sendMessage(),
                    decoration: const InputDecoration(
                      hintText: 'اكتب رسالتك...',
                      border: OutlineInputBorder(),
                      isDense: true,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                IconButton.filled(
                  onPressed: _sendMessage,
                  icon: const Icon(Icons.send_rounded),
                ),
              ],
            ),
          ],
        ),
      ),
    ],
  );
}

class _ChatMessage {
  const _ChatMessage({required this.text, required this.fromBot});

  final String text;
  final bool fromBot;
}

String _demoReply(String message) {
  final String text = message.toLowerCase();
  if (text.contains('توصيل') || text.contains('الشحن')) {
    return 'للاستفسار عن التوصيل إلى منطقتك، أرسل لنا رسالة واتساب وسنساعدك.';
  }
  if (text.contains('سعر') || text.contains('الأسعار')) {
    return 'تجد أسعار العطور في صفحة العطور. أرسل اسم العطر على واتساب إذا أردت التأكد من توفره.';
  }
  if (text.contains('طلب') || text.contains('اشتري') || text.contains('شراء')) {
    return 'يسعدنا تجهيز طلبك! أرسل اسم العطر والمنطقة عبر واتساب لإتمام الطلب.';
  }
  return 'شكرًا لرسالتك. يمكنني مساعدتك بالأسعار والطلبات والتوصيل. للاستفسارات الخاصة تواصل معنا عبر واتساب.';
}

class AccountPage extends StatefulWidget {
  const AccountPage({
    required this.user,
    required this.firebaseReady,
    required this.firebaseError,
    super.key,
  });

  final User? user;
  final bool firebaseReady;
  final Object? firebaseError;

  @override
  State<AccountPage> createState() => _AccountPageState();
}

class _AccountPageState extends State<AccountPage> {
  User? _authenticatedUser;

  Future<void> _openSignIn() async {
    final User? user = await Navigator.of(context).push<User>(
      MaterialPageRoute<User>(builder: (context) => const SignInScreen()),
    );
    if (mounted && user != null) {
      setState(() => _authenticatedUser = user);
    }
  }

  Future<void> _signOut() async {
    try {
      final FirebaseAuth auth = await _adminAuth();
      await auth.signOut();
      if (mounted) setState(() => _authenticatedUser = null);
    } on FirebaseAuthException catch (error) {
      if (mounted) _showMessage(context, 'تعذر تسجيل الخروج: ${error.message}');
    } catch (error) {
      if (mounted) _showMessage(context, 'تعذر تسجيل الخروج: $error');
    }
  }

  @override
  Widget build(BuildContext context) {
    final User? user = widget.user ?? _authenticatedUser;
    if (user == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.account_circle_outlined, size: 64, color: _gold),
              const SizedBox(height: 12),
              const Text('سجّل الدخول أو أنشئ حسابًا لمتابعة حسابك'),
              if (!widget.firebaseReady) ...[
                const SizedBox(height: 8),
                const Text(
                  'تعمل المصادقة بالحساب دون حفظ ملفك في قاعدة البيانات حاليًا.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: Colors.white60, fontSize: 12),
                ),
              ],
              const SizedBox(height: 12),
              FilledButton(
                onPressed: _openSignIn,
                child: const Text('تسجيل الدخول أو إنشاء حساب'),
              ),
            ],
          ),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          color: _surface,
          child: ListTile(
            leading: const CircleAvatar(
              backgroundColor: Color(0xFF3B301A),
              child: Icon(Icons.person, color: _gold),
            ),
            title: Text(user.displayName ?? 'زبون حسين رعد براند'),
            subtitle: Text(user.email ?? ''),
          ),
        ),
        if (widget.firebaseReady &&
            user.emailVerified &&
            user.email?.toLowerCase() == adminEmail.toLowerCase())
          ListTile(
            leading: const Icon(Icons.admin_panel_settings, color: _gold),
            title: const Text('لوحة الإدارة'),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (context) => AdminDashboard(firebaseReady: true),
              ),
            ),
          ),
        ListTile(
          leading: const Icon(Icons.logout),
          title: const Text('تسجيل الخروج'),
          onTap: _signOut,
        ),
      ],
    );
  }
}

class _EmailVerificationRequired implements Exception {
  const _EmailVerificationRequired();
}

class SignInScreen extends StatefulWidget {
  const SignInScreen({super.key});

  @override
  State<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends State<SignInScreen> {
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();
  final TextEditingController _emailController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();
  final TextEditingController _nameController = TextEditingController();
  bool _createAccount = false;
  bool _busy = false;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    _nameController.dispose();
    super.dispose();
  }

  Future<void> _runAuth(
    Future<UserCredential> Function(FirebaseAuth auth) action, {
    bool requireVerifiedEmail = false,
  }) async {
    setState(() => _busy = true);
    try {
      final FirebaseAuth auth = await _adminAuth();
      final UserCredential credential = await action(auth);
      User? user = credential.user;
      if (user == null) {
        throw StateError('لم يتم العثور على حساب بعد تسجيل الدخول.');
      }
      if (requireVerifiedEmail) {
        await user.reload();
        user = auth.currentUser;
        if (user?.emailVerified != true) {
          await auth.signOut();
          throw const _EmailVerificationRequired();
        }
      }
      if (mounted) Navigator.of(context).pop<User>(user);
    } on _EmailVerificationRequired {
      if (mounted) {
        _showMessage(
          context,
          'أكد بريدك الإلكتروني من رسالة التفعيل قبل تسجيل الدخول. يمكنك إعادة إرسالها من هنا.',
        );
      }
    } on FirebaseAuthException catch (error) {
      if (mounted) _showMessage(context, _authError(error));
    } catch (error) {
      if (mounted) _showMessage(context, 'تعذر تسجيل الدخول: $error');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _emailAuth() async {
    if (!_formKey.currentState!.validate()) return;
    final String email = _emailController.text.trim();
    final String password = _passwordController.text;
    if (_createAccount) {
      setState(() => _busy = true);
      try {
        final FirebaseAuth auth = await _adminAuth();
        final UserCredential credential = await auth
            .createUserWithEmailAndPassword(email: email, password: password);
        final User? user = credential.user;
        if (user == null) {
          throw StateError('لم يتم إنشاء حساب Firebase.');
        }
        try {
          await user.updateDisplayName(_nameController.text.trim());
          await user.sendEmailVerification();
        } finally {
          await auth.signOut();
        }
        if (mounted) {
          setState(() => _createAccount = false);
          _showMessage(
            context,
            'تم إنشاء الحساب. افتح رسالة التفعيل في بريدك، ثم سجّل الدخول.',
          );
        }
      } on FirebaseAuthException catch (error) {
        if (mounted) _showMessage(context, _authError(error));
      } catch (error) {
        if (mounted) _showMessage(context, 'تعذر إكمال التسجيل: $error');
      } finally {
        if (mounted) setState(() => _busy = false);
      }
      return;
    }

    await _runAuth(
      (auth) =>
          auth.signInWithEmailAndPassword(email: email, password: password),
      requireVerifiedEmail: true,
    );
  }

  Future<void> _resendVerificationEmail() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _busy = true);
    try {
      final FirebaseAuth auth = await _adminAuth();
      final UserCredential credential = await auth.signInWithEmailAndPassword(
        email: _emailController.text.trim(),
        password: _passwordController.text,
      );
      final User? user = credential.user;
      if (user == null) {
        throw StateError('تعذر العثور على حساب Firebase.');
      }
      try {
        await user.reload();
        final User? refreshedUser = auth.currentUser;
        if (refreshedUser?.emailVerified == true) {
          if (mounted) {
            _showMessage(context, 'البريد مؤكد بالفعل. سجّل الدخول الآن.');
          }
          return;
        }
        await user.sendEmailVerification();
        if (mounted) {
          _showMessage(
            context,
            'أُعيد إرسال رابط التفعيل إلى بريدك الإلكتروني.',
          );
        }
      } finally {
        await auth.signOut();
      }
    } on FirebaseAuthException catch (error) {
      if (mounted) _showMessage(context, _authError(error));
    } catch (error) {
      if (mounted) _showMessage(context, 'تعذر إرسال رابط التفعيل: $error');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _resetAdminPassword() async {
    setState(() => _busy = true);
    try {
      final FirebaseAuth auth = await _adminAuth();
      await auth.sendPasswordResetEmail(email: adminEmail);
      if (mounted) {
        _showMessage(
          context,
          'إذا كان الحساب مسجلًا، سيصل رابط إعادة كلمة المرور إلى $adminEmail.',
        );
      }
    } on FirebaseAuthException catch (error) {
      if (mounted) {
        _showMessage(
          context,
          'تعذر إرسال رابط الاستعادة: ${_authError(error)}',
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _facebookAuth() async {
    await _runAuth((auth) async {
      final LoginResult result = await FacebookAuth.instance.login(
        permissions: const ['email', 'public_profile'],
      );
      if (result.status != LoginStatus.success || result.accessToken == null) {
        throw StateError(result.message ?? 'لم يكتمل تسجيل الدخول بفيسبوك.');
      }
      final OAuthCredential credential = FacebookAuthProvider.credential(
        result.accessToken!.tokenString,
      );
      return auth.signInWithCredential(credential);
    });
  }

  Future<void> _googleAuth() async {
    await _runAuth((auth) {
      final GoogleAuthProvider provider = GoogleAuthProvider();
      return kIsWeb
          ? auth.signInWithPopup(provider)
          : auth.signInWithProvider(provider);
    });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(_createAccount ? 'إنشاء حساب' : 'تسجيل الدخول')),
    body: Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(22),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 460),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  'هلا وسهلا بيكم',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    color: _gold,
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 12),
                const Icon(Icons.spa_outlined, size: 58, color: _gold),
                const SizedBox(height: 12),
                Text(
                  _createAccount ? 'انضم إلى حسين رعد براند' : 'مرحبًا بعودتك',
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 22),
                if (_createAccount) ...[
                  TextFormField(
                    controller: _nameController,
                    decoration: const InputDecoration(
                      labelText: 'الاسم',
                      border: OutlineInputBorder(),
                    ),
                    validator: (value) =>
                        (value == null || value.trim().isEmpty)
                        ? 'أدخل اسمك'
                        : null,
                  ),
                  const SizedBox(height: 12),
                ],
                TextFormField(
                  controller: _emailController,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(
                    labelText: 'البريد الإلكتروني',
                    border: OutlineInputBorder(),
                  ),
                  validator: (value) => value != null && value.contains('@')
                      ? null
                      : 'أدخل بريدًا صحيحًا',
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _passwordController,
                  obscureText: true,
                  decoration: InputDecoration(
                    labelText: 'كلمة المرور',
                    border: const OutlineInputBorder(),
                    helperText: _createAccount
                        ? '8 أحرف على الأقل مع حرف ورقم.'
                        : null,
                  ),
                  validator: (value) {
                    if (value == null ||
                        value.length < (_createAccount ? 8 : 6)) {
                      return _createAccount
                          ? 'يجب أن تتكون كلمة المرور من 8 أحرف على الأقل'
                          : 'أدخل كلمة مرور صحيحة';
                    }
                    if (_createAccount &&
                        (!RegExp(r'[A-Za-z]').hasMatch(value) ||
                            !RegExp(r'[0-9]').hasMatch(value))) {
                      return 'أضف حرفًا واحدًا ورقمًا على الأقل';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: _busy ? null : _emailAuth,
                  child: _busy
                      ? const SizedBox.square(
                          dimension: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Text(_createAccount ? 'إنشاء الحساب' : 'دخول'),
                ),
                TextButton(
                  onPressed: _busy
                      ? null
                      : () => setState(() => _createAccount = !_createAccount),
                  child: Text(
                    _createAccount
                        ? 'لديك حساب؟ سجّل الدخول'
                        : 'ليس لديك حساب؟ أنشئ حسابًا',
                  ),
                ),
                if (!_createAccount)
                  TextButton.icon(
                    onPressed: _busy ? null : _resendVerificationEmail,
                    icon: const Icon(Icons.mark_email_unread_outlined),
                    label: const Text('إعادة إرسال رابط تفعيل البريد'),
                  ),
                if (!_createAccount)
                  TextButton.icon(
                    onPressed: _busy ? null : _resetAdminPassword,
                    icon: const Icon(Icons.mark_email_read_outlined),
                    label: const Text('إعادة كلمة مرور المدير عبر البريد'),
                  ),
                const Divider(height: 28),
                OutlinedButton.icon(
                  onPressed: _busy ? null : _googleAuth,
                  icon: const Icon(Icons.g_mobiledata),
                  label: const Text('المتابعة باستخدام Google'),
                ),
                OutlinedButton.icon(
                  onPressed: _busy ? null : _facebookAuth,
                  icon: const Icon(Icons.facebook),
                  label: const Text('المتابعة باستخدام Facebook'),
                ),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}

class NotificationsScreen extends StatelessWidget {
  const NotificationsScreen({required this.firebaseReady, super.key});

  final bool firebaseReady;

  Future<void> _enableNotifications(BuildContext context) async {
    try {
      final NotificationSettings settings = await FirebaseMessaging.instance
          .requestPermission();
      if (settings.authorizationStatus == AuthorizationStatus.denied) {
        throw StateError('تم رفض إذن الإشعارات من إعدادات الجهاز.');
      }
      await FirebaseMessaging.instance.subscribeToTopic('customers');
      if (context.mounted) {
        _showMessage(
          context,
          'تم تفعيل استقبال إشعارات المتجر على هذا الجهاز.',
        );
      }
    } catch (error) {
      if (context.mounted) {
        _showMessage(context, 'تعذر تفعيل الإشعارات: $error');
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('الإشعارات'),
      actions: [
        if (firebaseReady)
          IconButton(
            tooltip: 'تفعيل الإشعارات',
            onPressed: () => _enableNotifications(context),
            icon: const Icon(Icons.notifications_active_outlined),
          ),
      ],
    ),
    body: !firebaseReady
        ? const _EmptyState(
            icon: Icons.notifications_off_outlined,
            message: 'الإشعارات تحتاج إلى إعداد Firebase.',
          )
        : StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
            stream: PerfumeServices.notifications(),
            builder: (context, snapshot) {
              if (snapshot.hasError) {
                return _InlineError(
                  message: 'تعذر تحميل الإشعارات: ${snapshot.error}',
                );
              }
              final documents = snapshot.data?.docs ?? [];
              if (documents.isEmpty) {
                return const _EmptyState(
                  icon: Icons.notifications_none,
                  message: 'لا توجد إشعارات جديدة.',
                );
              }
              return ListView.builder(
                padding: const EdgeInsets.all(16),
                itemCount: documents.length,
                itemBuilder: (context, index) {
                  final Map<String, dynamic> data = documents[index].data();
                  return Card(
                    color: _surface,
                    child: ListTile(
                      leading: const CircleAvatar(
                        backgroundColor: Color(0xFF3B301A),
                        child: Icon(Icons.notifications, color: _gold),
                      ),
                      title: Text(data['title'] as String? ?? 'إشعار جديد'),
                      subtitle: Text(data['body'] as String? ?? ''),
                    ),
                  );
                },
              );
            },
          ),
  );
}

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('الإعدادات')),
    body: ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          color: _surface,
          child: ListTile(
            leading: const Icon(Icons.lock_outline, color: _gold),
            title: const Text('إعدادات التطبيق المحمية'),
            subtitle: const Text('تتطلب كلمة مرور حساب الإدارة'),
            trailing: const Icon(Icons.chevron_left),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (context) => const ProtectedSettingsScreen(),
              ),
            ),
          ),
        ),
        const SizedBox(height: 12),
        Card(
          color: _surface,
          child: Column(
            children: [
              const ListTile(
                leading: CircleAvatar(
                  backgroundColor: Color(0xFF3B301A),
                  child: Icon(Icons.code_rounded, color: _gold),
                ),
                title: Text(
                  'المطور أحمد علي',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
                subtitle: Text('للتواصل والدعم الفني'),
              ),
              const Divider(height: 1),
              ListTile(
                leading: const Icon(Icons.phone_outlined, color: _gold),
                title: const Text('+964 783 012 0286'),
                subtitle: const Text('حجز الطلب والتواصل عبر واتساب'),
                trailing: const Icon(Icons.open_in_new),
                onTap: () => _openWhatsApp(
                  context,
                  'مرحبًا، أريد الاستفسار عن طلب عطور.',
                ),
              ),
              ListTile(
                leading: const Icon(Icons.camera_alt_outlined, color: _gold),
                title: const Text('حساب إنستغرام: ham.b30'),
                subtitle: const Text('instagram.com/ham.b30'),
                trailing: const Icon(Icons.open_in_new),
                onTap: () =>
                    _openExternalLink(context, Uri.parse(_instagramUrl)),
              ),
              const Divider(height: 1),
              ListTile(
                leading: const Icon(Icons.phone_outlined, color: _gold),
                title: const Text('07821291268'),
                subtitle: const Text('اتصال بالمطور'),
                trailing: const Icon(Icons.open_in_new),
                onTap: () => _openExternalLink(
                  context,
                  Uri(scheme: 'tel', path: '07821291268'),
                ),
              ),
              ListTile(
                leading: const Icon(Icons.camera_alt_outlined, color: _gold),
                title: const Text('حساب المطور: dcci0'),
                subtitle: const Text('instagram.com/dcci0'),
                trailing: const Icon(Icons.open_in_new),
                onTap: () => _openExternalLink(
                  context,
                  Uri.https('www.instagram.com', '/dcci0/'),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        Card(
          color: _surface,
          child: FutureBuilder<PackageInfo>(
            future: PackageInfo.fromPlatform(),
            builder: (context, snapshot) => ListTile(
              leading: const Icon(Icons.info_outline, color: _gold),
              title: const Text('إصدار التطبيق'),
              subtitle: Text(
                snapshot.hasData
                    ? '${snapshot.data!.version} (${snapshot.data!.buildNumber})'
                    : snapshot.hasError
                    ? 'تعذر قراءة رقم الإصدار: ${snapshot.error}'
                    : 'جاري القراءة...',
              ),
            ),
          ),
        ),
      ],
    ),
  );
}

class ProtectedSettingsScreen extends StatefulWidget {
  const ProtectedSettingsScreen({super.key});

  @override
  State<ProtectedSettingsScreen> createState() =>
      _ProtectedSettingsScreenState();
}

class _ProtectedSettingsScreenState extends State<ProtectedSettingsScreen> {
  final GlobalKey<FormState> _settingsFormKey = GlobalKey<FormState>();
  final TextEditingController _passwordController = TextEditingController();
  final TextEditingController _confirmPasswordController =
      TextEditingController();
  final TextEditingController _storeNameController = TextEditingController(
    text: LocalStoreSettings.instance.storeName,
  );
  final TextEditingController _whatsAppController = TextEditingController(
    text: LocalStoreSettings.instance.whatsAppNumber,
  );
  bool _isBusy = false;
  bool _isUnlocked = false;
  bool _showPassword = false;
  bool _isCreatingPassword = false;

  @override
  void dispose() {
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    _storeNameController.dispose();
    _whatsAppController.dispose();
    super.dispose();
  }

  Future<void> _unlock() async {
    if (_passwordController.text.isEmpty) {
      _showMessage(context, 'أدخل كلمة مرور حساب الإدارة.');
      return;
    }

    setState(() => _isBusy = true);
    try {
      final FirebaseAuth auth = await _adminAuth();
      final UserCredential credential = await auth.signInWithEmailAndPassword(
        email: adminEmail,
        password: _passwordController.text,
      );
      await credential.user?.reload();
      final User? user = auth.currentUser;
      if (user?.email?.toLowerCase() != adminEmail.toLowerCase()) {
        await auth.signOut();
        throw StateError('تعذر التحقق من حساب الإدارة.');
      }
      if (user?.emailVerified != true) {
        try {
          await user?.sendEmailVerification();
        } finally {
          await auth.signOut();
        }
        throw StateError(
          'الحساب غير مؤكد؛ أرسلنا رابط التفعيل إلى $adminEmail.',
        );
      }
      if (mounted) setState(() => _isUnlocked = true);
    } on FirebaseAuthException catch (error) {
      if (mounted) _showMessage(context, _authError(error));
    } catch (error) {
      if (mounted) _showMessage(context, 'تعذر فتح الإعدادات: $error');
    } finally {
      if (mounted) setState(() => _isBusy = false);
    }
  }

  Future<void> _createInitialPassword() async {
    final String password = _passwordController.text;
    if (password.length < 8 ||
        !RegExp(r'[A-Za-z]').hasMatch(password) ||
        !RegExp(r'[0-9]').hasMatch(password)) {
      _showMessage(context, 'استخدم 8 أحرف على الأقل، بينها حرف ورقم.');
      return;
    }
    if (password != _confirmPasswordController.text) {
      _showMessage(context, 'كلمتا المرور غير متطابقتين.');
      return;
    }

    setState(() => _isBusy = true);
    try {
      final FirebaseAuth auth = await _adminAuth();
      final UserCredential credential = await auth
          .createUserWithEmailAndPassword(
            email: adminEmail,
            password: password,
          );
      final User? user = credential.user;
      if (user == null) {
        await auth.signOut();
        throw StateError('تعذر إنشاء حساب المدير.');
      }
      try {
        await user.sendEmailVerification();
      } finally {
        await auth.signOut();
      }
      if (mounted) {
        setState(() {
          _isCreatingPassword = false;
          _passwordController.clear();
          _confirmPasswordController.clear();
        });
        _showMessage(
          context,
          'أُنشئ الحساب وأُرسل رابط التفعيل إلى $adminEmail. '
          'فعّل البريد ثم سجّل الدخول بكلمة المرور التي أنشأتها.',
        );
      }
    } on FirebaseAuthException catch (error) {
      if (mounted) _showMessage(context, _authError(error));
    } catch (error) {
      if (mounted) _showMessage(context, 'تعذر إنشاء كلمة المرور: $error');
    } finally {
      if (mounted) setState(() => _isBusy = false);
    }
  }

  Future<void> _sendPasswordReset() async {
    setState(() => _isBusy = true);
    try {
      final FirebaseAuth auth = await _adminAuth();
      await auth.sendPasswordResetEmail(email: adminEmail);
      if (mounted) {
        _showMessage(
          context,
          'إذا كان الحساب موجودًا، سيصل رابط الاستعادة إلى $adminEmail. '
          'إذا كانت هذه أول مرة، اختر «إنشاء كلمة المرور لأول مرة».',
        );
      }
    } on FirebaseAuthException catch (error) {
      if (mounted) {
        _showMessage(
          context,
          'تعذر إرسال رابط الاستعادة: ${_authError(error)}',
        );
      }
    } catch (error) {
      if (mounted) _showMessage(context, 'تعذر إرسال رابط الاستعادة: $error');
    } finally {
      if (mounted) setState(() => _isBusy = false);
    }
  }

  Future<void> _saveLocalSettings() async {
    if (!_settingsFormKey.currentState!.validate()) return;

    setState(() => _isBusy = true);
    try {
      await LocalStoreSettings.instance.save(
        storeName: _storeNameController.text,
        whatsAppNumber: _whatsAppController.text,
      );
      if (mounted) _showMessage(context, 'تم حفظ إعدادات هذا الجهاز.');
    } catch (error) {
      if (mounted) _showMessage(context, 'تعذر حفظ الإعدادات: $error');
    } finally {
      if (mounted) setState(() => _isBusy = false);
    }
  }

  Future<void> _lockSettings() async {
    setState(() => _isBusy = true);
    try {
      await FirebaseAuth.instance.signOut();
      if (mounted) {
        setState(() {
          _isUnlocked = false;
          _passwordController.clear();
        });
      }
    } on FirebaseAuthException catch (error) {
      if (mounted) _showMessage(context, 'تعذر تسجيل الخروج: ${error.message}');
    } finally {
      if (mounted) setState(() => _isBusy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('إعدادات التطبيق المحمية'),
      actions: [
        if (_isUnlocked)
          IconButton(
            tooltip: 'قفل الإعدادات',
            onPressed: _isBusy ? null : _lockSettings,
            icon: const Icon(Icons.lock),
          ),
      ],
    ),
    body: _isUnlocked ? _buildLocalSettings() : _buildPasswordPrompt(),
  );

  Widget _buildPasswordPrompt() => ListView(
    padding: const EdgeInsets.all(20),
    children: [
      Card(
        color: const Color(0xFF2C2517),
        child: const Padding(
          padding: EdgeInsets.all(16),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(Icons.verified_user_outlined, color: _gold),
              SizedBox(width: 12),
              Expanded(
                child: Text(
                  'مكان خاص بالمدير فقط. لا تشارك كلمة المرور مع أي شخص.',
                  style: TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
      const SizedBox(height: 12),
      const Icon(Icons.admin_panel_settings_outlined, size: 56, color: _gold),
      const SizedBox(height: 12),
      const Text(
        'أدخل كلمة مرور حساب الإدارة للمتابعة.',
        textAlign: TextAlign.center,
      ),
      const SizedBox(height: 20),
      TextFormField(
        initialValue: adminEmail,
        readOnly: true,
        decoration: const InputDecoration(
          labelText: 'البريد الإلكتروني للمدير',
          border: OutlineInputBorder(),
        ),
      ),
      const SizedBox(height: 12),
      TextField(
        controller: _passwordController,
        obscureText: !_showPassword,
        enabled: !_isBusy,
        onSubmitted: (_) =>
            _isCreatingPassword ? _createInitialPassword() : _unlock(),
        decoration: InputDecoration(
          labelText: _isCreatingPassword
              ? 'إنشاء كلمة مرور جديدة'
              : 'كلمة المرور',
          border: const OutlineInputBorder(),
          suffixIcon: IconButton(
            tooltip: _showPassword ? 'إخفاء كلمة المرور' : 'إظهار كلمة المرور',
            onPressed: () => setState(() => _showPassword = !_showPassword),
            icon: Icon(_showPassword ? Icons.visibility_off : Icons.visibility),
          ),
        ),
      ),
      if (_isCreatingPassword) ...[
        const SizedBox(height: 12),
        TextField(
          controller: _confirmPasswordController,
          obscureText: !_showPassword,
          enabled: !_isBusy,
          onSubmitted: (_) => _createInitialPassword(),
          decoration: const InputDecoration(
            labelText: 'تأكيد كلمة المرور',
            border: OutlineInputBorder(),
          ),
        ),
      ],
      const SizedBox(height: 16),
      FilledButton.icon(
        onPressed: _isBusy
            ? null
            : _isCreatingPassword
            ? _createInitialPassword
            : _unlock,
        icon: Icon(
          _isCreatingPassword ? Icons.person_add_alt : Icons.lock_open,
        ),
        label: Text(
          _isCreatingPassword ? 'إنشاء كلمة المرور لأول مرة' : 'فتح الإعدادات',
        ),
      ),
      if (!_isCreatingPassword)
        TextButton(
          onPressed: _isBusy ? null : _sendPasswordReset,
          child: const Text('نسيت كلمة المرور؟ أرسل رابط الاستعادة بالبريد'),
        ),
      TextButton(
        onPressed: _isBusy
            ? null
            : () => setState(() {
                _isCreatingPassword = !_isCreatingPassword;
                _passwordController.clear();
                _confirmPasswordController.clear();
              }),
        child: Text(
          _isCreatingPassword
              ? 'لدي كلمة مرور بالفعل'
              : 'أول مرة؟ إنشاء كلمة مرور المدير',
        ),
      ),
    ],
  );

  Widget _buildLocalSettings() => Form(
    key: _settingsFormKey,
    child: ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: const Color(0xFF2C2517),
            borderRadius: BorderRadius.circular(12),
          ),
          child: const Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(Icons.verified_user_outlined, color: _gold),
              SizedBox(width: 10),
              Expanded(
                child: Text(
                  'منطقة المدير المحمية — استخدم هذه الإعدادات بعناية.',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        const Text(
          'تُحفظ هذه الخيارات على هذا الجهاز فقط، ولا تتصل بقاعدة البيانات.',
          style: TextStyle(color: Colors.white70),
        ),
        const SizedBox(height: 20),
        TextFormField(
          controller: _storeNameController,
          maxLength: 40,
          validator: (value) {
            if (value == null || value.trim().isEmpty) {
              return 'اكتب اسم المتجر.';
            }
            if (value.trim().length > 40) return 'الحد الأقصى 40 حرفًا.';
            return null;
          },
          decoration: const InputDecoration(
            labelText: 'اسم المتجر',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 12),
        TextFormField(
          controller: _whatsAppController,
          keyboardType: TextInputType.phone,
          validator: (value) {
            final String phone = (value ?? '').replaceAll(
              RegExp(r'[\s()+-]'),
              '',
            );
            if (!RegExp(r'^[0-9]{8,15}$').hasMatch(phone)) {
              return 'أدخل رقمًا دوليًا صحيحًا مع رمز الدولة.';
            }
            return null;
          },
          decoration: const InputDecoration(
            labelText: 'رقم واتساب مع رمز الدولة',
            hintText: '9647XXXXXXXX',
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: _isBusy ? null : _saveLocalSettings,
          icon: const Icon(Icons.save_outlined),
          label: const Text('حفظ الإعدادات'),
        ),
      ],
    ),
  );
}

class AdminDashboard extends StatelessWidget {
  const AdminDashboard({required this.firebaseReady, super.key});

  final bool firebaseReady;

  bool _isAdmin() =>
      FirebaseAuth.instance.currentUser?.emailVerified == true &&
      FirebaseAuth.instance.currentUser?.email?.toLowerCase() ==
          adminEmail.toLowerCase();

  @override
  Widget build(BuildContext context) {
    if (!firebaseReady || !_isAdmin()) {
      return Scaffold(
        appBar: AppBar(title: const Text('لوحة الإدارة')),
        body: const _EmptyState(
          icon: Icons.lock_outline,
          message: 'هذه الصفحة مخصصة لحساب الإدارة المعتمد فقط.',
        ),
      );
    }
    return Scaffold(
      appBar: AppBar(title: const Text('إدارة المتجر')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _CustomerCountCard(),
          const SizedBox(height: 18),
          const Text(
            'إدارة المحتوى',
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 10),
          _AdminActionCard(
            icon: Icons.add_box_outlined,
            title: 'إضافة عطر',
            subtitle: 'اسم، سعر، وصف وصورة للمنتج',
            onTap: () => _showAddProduct(context),
          ),
          _AdminActionCard(
            icon: Icons.photo_library_outlined,
            title: 'إضافة صورة إعلانية',
            subtitle: 'إدارة الصور الست الظاهرة في الرئيسية',
            onTap: () => _addBanner(context),
          ),
          _AdminActionCard(
            icon: Icons.post_add_outlined,
            title: 'نشر منشور',
            subtitle: 'إضافة خبر أو عرض إلى واجهة المتجر',
            onTap: () => _showAddPost(context),
          ),
          _AdminActionCard(
            icon: Icons.manage_search_outlined,
            title: 'إدارة المنشورات والصور',
            subtitle: 'عرض وحذف المنشورات والعطور والإعلانات المنشورة',
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (context) => const _ContentManagementScreen(),
              ),
            ),
          ),
          _AdminActionCard(
            icon: Icons.campaign_outlined,
            title: 'إرسال إشعار للزبائن',
            subtitle: 'نشر إشعار إلى الأجهزة المشتركة في الإشعارات',
            onTap: () => _showNotificationDialog(context),
          ),
          _AdminActionCard(
            icon: Icons.system_update_alt,
            title: 'إصدار تحديث وإيقاف النسخ القديمة',
            subtitle: 'تحديد أقل إصدار مسموح ورابط التحديث',
            onTap: () => _showReleaseDialog(context),
          ),
          const SizedBox(height: 10),
          const Text(
            'تُحمى هذه العمليات أيضًا بقواعد Firebase، وليس بإخفاء الزر فقط.',
            style: TextStyle(color: Colors.white54, fontSize: 12),
          ),
        ],
      ),
    );
  }

  Future<void> _addBanner(BuildContext context) async {
    try {
      final QuerySnapshot<Map<String, dynamic>> current =
          await FirebaseFirestore.instance.collection('banners').get();
      if (current.docs.length >= 6) {
        if (context.mounted) {
          _showMessage(context, 'اكتمل العدد الأقصى للصور الإعلانية وهو 6.');
        }
        return;
      }
      final XFile? image = await ImagePicker().pickImage(
        source: ImageSource.gallery,
        imageQuality: 85,
        maxWidth: 1800,
      );
      if (image == null) return;
      final String url = await PerfumeServices.uploadImage(image, 'banners');
      await PerfumeServices.addBanner(
        imageUrl: url,
        position: current.docs.length,
      );
      if (context.mounted) _showMessage(context, 'تم نشر الصورة الإعلانية.');
    } catch (error) {
      if (context.mounted) _showMessage(context, 'تعذر نشر الصورة: $error');
    }
  }

  Future<void> _showAddProduct(BuildContext context) async {
    final bool? saved = await showDialog<bool>(
      context: context,
      builder: (context) => const _AddProductDialog(),
    );
    if (saved == true && context.mounted) {
      _showMessage(context, 'تمت إضافة العطر إلى المتجر.');
    }
  }

  Future<void> _showAddPost(BuildContext context) async {
    final TextEditingController title = TextEditingController();
    final TextEditingController body = TextEditingController();
    XFile? image;
    Uint8List? imageBytes;
    final bool? saved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('نشر منشور'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: title,
                  decoration: const InputDecoration(labelText: 'عنوان المنشور'),
                ),
                TextField(
                  controller: body,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: 'نص المنشور'),
                ),
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: () async {
                    final XFile? picked = await ImagePicker().pickImage(
                      source: ImageSource.gallery,
                      imageQuality: 85,
                    );
                    if (picked != null) {
                      final bytes = await picked.readAsBytes();
                      setDialogState(() {
                        image = picked;
                        imageBytes = bytes;
                      });
                    }
                  },
                  icon: const Icon(Icons.image_outlined),
                  label: Text(image?.name ?? 'اختيار صورة العطر (مطلوبة)'),
                ),
                if (imageBytes != null) ...[
                  const SizedBox(height: 10),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(12),
                    child: Image.memory(
                      imageBytes!,
                      height: 150,
                      width: double.infinity,
                      fit: BoxFit.cover,
                    ),
                  ),
                ],
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('إلغاء'),
            ),
            FilledButton(
              onPressed: image == null
                  ? null
                  : () async {
                if (title.text.trim().isEmpty) {
                  _showMessage(dialogContext, 'اكتب عنوان المنشور أولاً.');
                  return;
                }
                try {
                  final String imageUrl = await PerfumeServices.uploadImage(
                    image!,
                    'posts',
                  );
                  await PerfumeServices.addPost(
                    title: title.text.trim(),
                    body: body.text.trim(),
                    imageUrl: imageUrl,
                  );
                  if (dialogContext.mounted) {
                    Navigator.pop(dialogContext, true);
                  }
                } catch (error) {
                  if (dialogContext.mounted) {
                    _showMessage(dialogContext, 'تعذر نشر المنشور: $error');
                  }
                }
              },
              child: const Text('نشر'),
            ),
          ],
        ),
      ),
    );
    title.dispose();
    body.dispose();
    if (saved == true && context.mounted) {
      _showMessage(context, 'تم نشر المنشور.');
    }
  }

  Future<void> _showNotificationDialog(BuildContext context) async {
    final TextEditingController title = TextEditingController();
    final TextEditingController body = TextEditingController();
    final bool? saved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('إشعار جديد'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: title,
              decoration: const InputDecoration(labelText: 'عنوان الإشعار'),
            ),
            TextField(
              controller: body,
              maxLines: 3,
              decoration: const InputDecoration(labelText: 'نص الإشعار'),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('إلغاء'),
          ),
          FilledButton(
            onPressed: () async {
              if (title.text.trim().isEmpty || body.text.trim().isEmpty) return;
              try {
                await PerfumeServices.publishNotification(
                  title: title.text.trim(),
                  body: body.text.trim(),
                  adminEmail: FirebaseAuth.instance.currentUser!.email!,
                );
                if (dialogContext.mounted) {
                  Navigator.pop(dialogContext, true);
                }
              } catch (error) {
                if (dialogContext.mounted) {
                  _showMessage(dialogContext, 'تعذر إرسال الإشعار: $error');
                }
              }
            },
            child: const Text('إرسال'),
          ),
        ],
      ),
    );
    title.dispose();
    body.dispose();
    if (saved == true && context.mounted) {
      _showMessage(
        context,
        'تم حفظ الإشعار، ويجري إرساله إلى الأجهزة المشتركة.',
      );
    }
  }

  Future<void> _showReleaseDialog(BuildContext context) async {
    final PackageInfo installed = await PackageInfo.fromPlatform();
    if (!context.mounted) return;
    final TextEditingController latestVersion = TextEditingController();
    final TextEditingController minimumVersion = TextEditingController(
      text: installed.version,
    );
    final TextEditingController downloadUrl = TextEditingController();
    final TextEditingController notes = TextEditingController();
    PlatformFile? releaseFile;
    bool publishing = false;
    final bool? saved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('نشر تحديث التطبيق'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'الإصدار المثبت حاليًا: ${installed.version}. '
                  'يمكنك رفع APK للأندرويد أو إدخال رابط المتجر.',
                  style: const TextStyle(color: Colors.white70, fontSize: 12),
                ),
                TextField(
                  controller: latestVersion,
                  decoration: const InputDecoration(
                    labelText: 'رقم الإصدار الجديد',
                    hintText: 'مثال: 1.1.0',
                  ),
                ),
                TextField(
                  controller: minimumVersion,
                  decoration: const InputDecoration(
                    labelText: 'أقل إصدار مسموح',
                    hintText: 'مثال: 1.0.1',
                  ),
                ),
                const SizedBox(height: 8),
                OutlinedButton.icon(
                  onPressed: publishing
                      ? null
                      : () async {
                          final PlatformFile? selected =
                              await FilePicker.pickFile(
                                type: FileType.custom,
                                allowedExtensions: const ['apk'],
                              );
                          if (selected != null) {
                            setDialogState(() => releaseFile = selected);
                          }
                        },
                  icon: const Icon(Icons.upload_file),
                  label: Text(releaseFile?.name ?? 'رفع ملف APK (اختياري)'),
                ),
                TextField(
                  controller: downloadUrl,
                  keyboardType: TextInputType.url,
                  decoration: const InputDecoration(
                    labelText: 'أو رابط HTTPS للمتجر',
                    hintText: 'رابط Google Play أو App Store',
                  ),
                ),
                TextField(
                  controller: notes,
                  maxLines: 2,
                  decoration: const InputDecoration(
                    labelText: 'ملاحظات التحديث (اختياري)',
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: publishing
                  ? null
                  : () => Navigator.pop(dialogContext, false),
              child: const Text('إلغاء'),
            ),
            FilledButton(
              onPressed: publishing
                  ? null
                  : () async {
                      final String latest = latestVersion.text.trim();
                      final String minimum = minimumVersion.text.trim();
                      final Uri? link = Uri.tryParse(downloadUrl.text.trim());
                      if (!_isValidVersion(latest) ||
                          !_isValidVersion(minimum) ||
                          _compareVersions(latest, installed.version) < 0 ||
                          _compareVersions(minimum, latest) > 0) {
                        _showMessage(
                          dialogContext,
                          'تحقق من رقم الإصدار والحد الأدنى؛ يجب ألا يتجاوز الحد الإصدار الجديد أو إصدار التطبيق المثبت.',
                        );
                        return;
                      }
                      final bool validLink =
                          link != null &&
                          link.scheme == 'https' &&
                          link.host.isNotEmpty;
                      if (releaseFile == null && !validLink) {
                        _showMessage(
                          dialogContext,
                          'ارفع ملف APK أو أدخل رابط متجر يبدأ بـ HTTPS.',
                        );
                        return;
                      }
                      setDialogState(() => publishing = true);
                      try {
                        final String resolvedUrl = releaseFile == null
                            ? link!.toString()
                            : await PerfumeServices.uploadReleaseFile(
                                releaseFile!,
                              );
                        await PerfumeServices.publishRelease(
                          latestVersion: latest,
                          minimumVersion: minimum,
                          downloadUrl: resolvedUrl,
                          releaseNotes: notes.text.trim(),
                          adminEmail: FirebaseAuth.instance.currentUser!.email!,
                        );
                        if (dialogContext.mounted) {
                          Navigator.pop(dialogContext, true);
                        }
                      } catch (error) {
                        if (dialogContext.mounted) {
                          setDialogState(() => publishing = false);
                          _showMessage(
                            dialogContext,
                            'تعذر نشر التحديث: $error',
                          );
                        }
                      }
                    },
              child: publishing
                  ? const SizedBox.square(
                      dimension: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Text('نشر التحديث'),
            ),
          ],
        ),
      ),
    );
    latestVersion.dispose();
    minimumVersion.dispose();
    downloadUrl.dispose();
    notes.dispose();
    if (saved == true && context.mounted) {
      _showMessage(context, 'تم نشر الإصدار؛ ستُطلب الترقية من النسخ الأقدم.');
    }
  }
}

class _CustomerCountCard extends StatelessWidget {
  @override
  Widget build(
    BuildContext context,
  ) => StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
    stream: PerfumeServices.customers(),
    builder: (context, snapshot) {
      if (snapshot.hasError) {
        return _InlineError(
          message: 'تعذر قراءة عدد الزبائن: ${snapshot.error}',
        );
      }
      return Card(
        color: const Color(0xFF2C2517),
        child: ListTile(
          leading: const Icon(Icons.groups_outlined, color: _gold, size: 32),
          title: const Text('الزبائن المسجلون'),
          subtitle: Text(
            snapshot.hasData
                ? '${snapshot.data!.docs.where((document) => document.data()['email'] != adminEmail).length} حساب'
                : 'جاري التحميل...',
          ),
        ),
      );
    },
  );
}

class _AdminActionCard extends StatelessWidget {
  const _AdminActionCard({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Card(
    color: _surface,
    child: ListTile(
      leading: Icon(icon, color: _gold),
      title: Text(title),
      subtitle: Text(subtitle),
      trailing: const Icon(Icons.chevron_left),
      onTap: onTap,
    ),
  );
}

class _AddProductDialog extends StatefulWidget {
  const _AddProductDialog();

  @override
  State<_AddProductDialog> createState() => _AddProductDialogState();
}

class _AddProductDialogState extends State<_AddProductDialog> {
  final TextEditingController _name = TextEditingController();
  final TextEditingController _description = TextEditingController();
  final TextEditingController _price = TextEditingController();
  XFile? _image;
  bool _saving = false;

  @override
  void dispose() {
    _name.dispose();
    _description.dispose();
    _price.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final int? price = int.tryParse(_price.text.trim());
    if (_name.text.trim().isEmpty || price == null || price <= 0) {
      _showMessage(context, 'أدخل اسم العطر وسعرًا صحيحًا.');
      return;
    }
    setState(() => _saving = true);
    try {
      final String? imageUrl = _image == null
          ? null
          : await PerfumeServices.uploadImage(_image!, 'products');
      await PerfumeServices.addProduct(
        name: _name.text.trim(),
        description: _description.text.trim(),
        price: price,
        imageUrl: imageUrl ?? '',
      );
      if (mounted) Navigator.pop(context, true);
    } catch (error) {
      if (mounted) _showMessage(context, 'تعذرت إضافة العطر: $error');
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('إضافة عطر'),
    content: SingleChildScrollView(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          TextField(
            controller: _name,
            decoration: const InputDecoration(labelText: 'اسم العطر'),
          ),
          TextField(
            controller: _description,
            decoration: const InputDecoration(labelText: 'الوصف'),
          ),
          TextField(
            controller: _price,
            keyboardType: TextInputType.number,
            decoration: const InputDecoration(
              labelText: 'السعر بالدينار العراقي',
            ),
          ),
          const SizedBox(height: 10),
          OutlinedButton.icon(
            onPressed: () async {
              final XFile? picked = await ImagePicker().pickImage(
                source: ImageSource.gallery,
                imageQuality: 85,
              );
              if (picked != null) setState(() => _image = picked);
            },
            icon: const Icon(Icons.add_photo_alternate_outlined),
            label: Text(_image?.name ?? 'اختيار صورة'),
          ),
        ],
      ),
    ),
    actions: [
      TextButton(
        onPressed: _saving ? null : () => Navigator.pop(context, false),
        child: const Text('إلغاء'),
      ),
      FilledButton(
        onPressed: _saving ? null : _save,
        child: _saving
            ? const SizedBox.square(
                dimension: 18,
                child: CircularProgressIndicator(strokeWidth: 2),
              )
            : const Text('حفظ'),
      ),
    ],
  );
}

enum _ManagedContentType { post, product, banner }

class _ContentManagementScreen extends StatelessWidget {
  const _ContentManagementScreen();

  bool _isAdmin() =>
      FirebaseAuth.instance.currentUser?.emailVerified == true &&
      FirebaseAuth.instance.currentUser?.email?.toLowerCase() ==
          adminEmail.toLowerCase();

  @override
  Widget build(BuildContext context) {
    if (!_isAdmin()) {
      return Scaffold(
        appBar: AppBar(title: const Text('إدارة المحتوى')),
        body: const _EmptyState(
          icon: Icons.lock_outline,
          message: 'هذه الصفحة مخصصة لحساب المدير فقط.',
        ),
      );
    }

    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('إدارة المنشورات والصور'),
          bottom: const TabBar(
            tabs: [
              Tab(text: 'المنشورات'),
              Tab(text: 'العطور'),
              Tab(text: 'الإعلانات'),
            ],
          ),
        ),
        body: const TabBarView(
          children: [
            _ManagedContentTab(type: _ManagedContentType.post),
            _ManagedContentTab(type: _ManagedContentType.product),
            _ManagedContentTab(type: _ManagedContentType.banner),
          ],
        ),
      ),
    );
  }
}

class _ManagedContentTab extends StatelessWidget {
  const _ManagedContentTab({required this.type});

  final _ManagedContentType type;

  Stream<QuerySnapshot<Map<String, dynamic>>> _stream() {
    switch (type) {
      case _ManagedContentType.post:
        return PerfumeServices.posts();
      case _ManagedContentType.product:
        return PerfumeServices.products();
      case _ManagedContentType.banner:
        return PerfumeServices.banners();
    }
  }

  @override
  Widget build(BuildContext context) =>
      StreamBuilder<QuerySnapshot<Map<String, dynamic>>>(
        stream: _stream(),
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            return _InlineError(
              message: 'تعذر تحميل المحتوى: ${snapshot.error}',
            );
          }
          if (!snapshot.hasData) {
            return const Center(child: CircularProgressIndicator(color: _gold));
          }
          final List<QueryDocumentSnapshot<Map<String, dynamic>>> documents =
              snapshot.data!.docs;
          if (documents.isEmpty) {
            return const _EmptyState(
              icon: Icons.photo_library_outlined,
              message: 'لا يوجد محتوى منشور هنا.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.all(14),
            itemCount: documents.length,
            separatorBuilder: (context, index) => const SizedBox(height: 8),
            itemBuilder: (context, index) =>
                _ManagedContentTile(type: type, document: documents[index]),
          );
        },
      );
}

class _ManagedContentTile extends StatelessWidget {
  const _ManagedContentTile({required this.type, required this.document});

  final _ManagedContentType type;
  final QueryDocumentSnapshot<Map<String, dynamic>> document;

  String _title(Map<String, dynamic> data) {
    switch (type) {
      case _ManagedContentType.post:
        return data['title'] as String? ?? 'منشور بدون عنوان';
      case _ManagedContentType.product:
        return data['name'] as String? ?? 'عطر بدون اسم';
      case _ManagedContentType.banner:
        return 'إعلان رقم ${(data['position'] as int? ?? 0) + 1}';
    }
  }

  String? _image(Map<String, dynamic> data) {
    return data['imageUrl'] as String?;
  }

  Future<void> _delete(BuildContext context) async {
    final Map<String, dynamic> data = document.data();
    final bool? confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('تأكيد الحذف'),
        content: Text('هل تريد حذف "${_title(data)}"؟'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('إلغاء'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('حذف'),
          ),
        ],
      ),
    );
    if (confirmed != true || !context.mounted) return;

    try {
      final String? imageUrl = _image(data);
      switch (type) {
        case _ManagedContentType.post:
          await PerfumeServices.deletePost(
            postId: document.id,
            imageUrl: imageUrl,
          );
          break;
        case _ManagedContentType.product:
          await PerfumeServices.deleteProduct(
            productId: document.id,
            imageUrl: imageUrl,
          );
          break;
        case _ManagedContentType.banner:
          await PerfumeServices.deleteBanner(
            bannerId: document.id,
            imageUrl: imageUrl,
          );
          break;
      }
      if (context.mounted) _showMessage(context, 'تم حذف المحتوى والصورة.');
    } catch (error) {
      if (context.mounted) _showMessage(context, 'تعذر حذف المحتوى: $error');
    }
  }

  @override
  Widget build(BuildContext context) {
    final Map<String, dynamic> data = document.data();
    final String? imageUrl = _image(data);
    final String subtitle;
    if (type == _ManagedContentType.product) {
      subtitle = '${_formatPrice(_asInt(data['price']))} د.ع';
    } else if (type == _ManagedContentType.post) {
      subtitle = data['body'] as String? ?? '';
    } else {
      subtitle = 'صورة إعلانية';
    }

    return Card(
      color: _surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: _walnut.withValues(alpha: 0.55)),
      ),
      child: ListTile(
        leading: imageUrl == null || imageUrl.isEmpty
            ? const CircleAvatar(
                backgroundColor: _walnutDark,
                child: Icon(Icons.image_outlined, color: _walnut),
              )
            : ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: SizedBox(
                  width: 52,
                  height: 52,
                  child: _PerfumeImage(
                    imageUrl: imageUrl,
                    placeholderIcon: Icons.broken_image_outlined,
                  ),
                ),
              ),
        title: Text(_title(data)),
        subtitle: Text(subtitle, maxLines: 1, overflow: TextOverflow.ellipsis),
        trailing: IconButton(
          tooltip: 'حذف',
          onPressed: () => _delete(context),
          icon: const Icon(Icons.delete_outline, color: Colors.redAccent),
        ),
      ),
    );
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({required this.icon, required this.message});

  final IconData icon;
  final String message;

  @override
  Widget build(BuildContext context) => Center(
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 48, color: _gold.withValues(alpha: 0.75)),
          const SizedBox(height: 12),
          Text(
            message,
            textAlign: TextAlign.center,
            style: const TextStyle(color: Colors.white70),
          ),
        ],
      ),
    ),
  );
}

class _InlineError extends StatelessWidget {
  const _InlineError({required this.message});

  final String message;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.all(14),
    child: Row(
      children: [
        const Icon(Icons.error_outline, color: Colors.redAccent),
        const SizedBox(width: 8),
        Expanded(child: Text(message, style: const TextStyle(fontSize: 12))),
      ],
    ),
  );
}

Future<void> _orderOnWhatsApp(
  BuildContext context, {
  required String name,
  required int price,
}) async {
  final String message =
      'مرحبًا، أريد طلب $name بسعر ${_formatPrice(price)} دينار عراقي.';
  await _openWhatsApp(context, message);
}

Future<void> _openWhatsApp(BuildContext context, String message) async {
  final Uri uri = Uri.https(
    'wa.me',
    '/${LocalStoreSettings.instance.whatsAppNumber}',
    {'text': message},
  );
  try {
    final bool opened = await launchUrl(
      uri,
      mode: LaunchMode.externalApplication,
    );
    if (!opened && context.mounted) {
      _showMessage(context, 'تعذر فتح واتساب. تحقق من تثبيت التطبيق.');
    }
  } catch (error) {
    if (context.mounted) _showMessage(context, 'تعذر فتح واتساب: $error');
  }
}

Future<void> _openExternalLink(BuildContext context, Uri uri) async {
  try {
    final bool opened = await launchUrl(
      uri,
      mode: LaunchMode.externalApplication,
    );
    if (!opened && context.mounted) {
      _showMessage(context, 'تعذر فتح الرابط.');
    }
  } catch (error) {
    if (context.mounted) _showMessage(context, 'تعذر فتح الرابط: $error');
  }
}

void _showMessage(BuildContext context, String message) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(message)));
}

int _asInt(Object? value) {
  if (value is int) return value;
  if (value is num) return value.round();
  return int.tryParse(value?.toString() ?? '') ?? 0;
}

String _formatPrice(int price) => price.toString().replaceAllMapped(
  RegExp(r'\B(?=(\d{3})+(?!\d))'),
  (match) => ',',
);

bool _isValidVersion(String version) =>
    RegExp(r'^\d+\.\d+\.\d+$').hasMatch(version);

int _compareVersions(String first, String second) {
  if (!_isValidVersion(first) || !_isValidVersion(second)) {
    throw FormatException('إصدار غير صالح.');
  }
  final List<int> firstParts = first.split('.').map(int.parse).toList();
  final List<int> secondParts = second.split('.').map(int.parse).toList();
  for (var index = 0; index < firstParts.length; index++) {
    final int comparison = firstParts[index].compareTo(secondParts[index]);
    if (comparison != 0) return comparison;
  }
  return 0;
}

String _authError(FirebaseAuthException error) {
  switch (error.code) {
    case 'configuration-not-found':
      return 'خدمة Firebase Authentication غير مهيأة لهذا المشروع. '
          'فعّلها من Firebase Console ثم فعّل طريقة الدخول المطلوبة.';
    case 'email-already-in-use':
      return 'يوجد حساب لهذا البريد بالفعل؛ سجّل الدخول أو استخدم استعادة كلمة المرور.';
    case 'invalid-email':
      return 'صيغة البريد الإلكتروني غير صحيحة.';
    case 'weak-password':
      return 'كلمة المرور ضعيفة؛ استخدم 8 أحرف على الأقل، بينها حرف ورقم.';
    case 'operation-not-allowed':
      return 'فعّل طريقة الدخول المطلوبة من Firebase Console > Authentication > Sign-in method.';
    case 'unauthorized-domain':
      return 'أضف نطاق التطبيق، مثل localhost، إلى النطاقات المسموح بها في Firebase Authentication.';
    case 'popup-blocked':
      return 'اسمح بالنوافذ المنبثقة لهذا الموقع ثم أعد محاولة تسجيل الدخول.';
    case 'popup-closed-by-user':
      return 'أُغلقت نافذة تسجيل الدخول قبل اكتمال العملية.';
    case 'api-key-not-valid':
    case 'app-not-authorized':
      return 'تحقق من إعدادات تطبيق الويب في Firebase.';
    case 'too-many-requests':
      return 'محاولات كثيرة. انتظر قليلًا ثم حاول مجددًا.';
    case 'user-not-found':
      return 'لا يوجد حساب مدير بعد؛ اختر إنشاء كلمة مرور المدير لأول مرة.';
    case 'wrong-password':
    case 'invalid-credential':
      return 'البريد أو كلمة المرور غير صحيحة.';
    case 'network-request-failed':
      return 'تحقق من اتصال الإنترنت وحاول مجددًا.';
    default:
      return 'تعذر إكمال تسجيل الدخول: ${error.message ?? error.code}';
  }
}

const List<Map<String, dynamic>> _demoProducts = [
  {
    'name': 'عود ملكي عراقي',
    'description': 'نفحات شرقية فاخرة',
    'price': 120000,
    'imageUrl': '',
  },
  {
    'name': 'ليالي دجلة',
    'description': 'عطر دافئ للمناسبات',
    'price': 60000,
    'imageUrl': '',
  },
  {
    'name': 'عطر الجوهرة',
    'description': 'اختيار أنيق لكل يوم',
    'price': 75000,
    'imageUrl': '',
  },
  {
    'name': 'مسك بغداد',
    'description': 'لمسة عراقية أصيلة',
    'price': 45000,
    'imageUrl': '',
  },
];

root.mainloop()
