import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'design.dart';
import 'screen_view.dart';
import 'session.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
  final catalog = await DesignCatalog.load();
  runApp(JobbyApp(session: JobbySession(catalog)));
}

class JobbyApp extends StatelessWidget {
  const JobbyApp({super.key, required this.session, this.capture = false});

  final JobbySession session;
  final bool capture;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Jobby',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      fontFamily: 'Epilogue',
      scaffoldBackgroundColor: Colors.white,
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xff6118dc)),
    ),
    builder: (context, child) => capture
        ? MediaQuery(
            data: MediaQuery.of(context).copyWith(size: const Size(375, 812)),
            child: child!,
          )
        : child!,
    home: _JobbyHome(session: session, capture: capture),
  );
}

class _JobbyHome extends StatefulWidget {
  const _JobbyHome({required this.session, required this.capture});

  final JobbySession session;
  final bool capture;

  @override
  State<_JobbyHome> createState() => _JobbyHomeState();
}

class _JobbyHomeState extends State<_JobbyHome> {
  Timer? _splash;
  JobbySession get session => widget.session;

  @override
  void initState() {
    super.initState();
    if (!widget.capture && session.screenId == '91:852') {
      _splash = Timer(const Duration(milliseconds: 900), () {
        if (mounted && session.screenId == '91:852') {
          session.go('94:1899', replace: true);
        }
      });
    }
  }

  @override
  void dispose() {
    _splash?.cancel();
    super.dispose();
  }

  void _notice(String text) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(text)));
  }

  Future<void> _chooseRole() async {
    final choice = await showModalBottomSheet<String>(
      context: context,
      showDragHandle: true,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.person_search_outlined),
              title: const Text('Candidate'),
              subtitle: const Text('Find jobs and manage your applications'),
              onTap: () => Navigator.pop(context, 'candidate'),
            ),
            ListTile(
              leading: const Icon(Icons.business_center_outlined),
              title: const Text('Employer'),
              subtitle: const Text('Post jobs and manage candidates'),
              onTap: () => Navigator.pop(context, 'employer'),
            ),
            ListTile(
              leading: const Icon(Icons.grid_view_outlined),
              title: const Text('Design screens'),
              onTap: () => Navigator.pop(context, 'index'),
            ),
          ],
        ),
      ),
    );
    if (!mounted || choice == null) return;
    if (choice == 'index') {
      final id = await Navigator.of(context).push<String>(
        MaterialPageRoute(
          builder: (context) => _DesignIndex(catalog: session.catalog),
        ),
      );
      if (mounted && id != null) session.preview(id);
    } else {
      session.openRole(Role.values.byName(choice));
    }
  }

  Future<void> _handle(DesignControl control) async {
    final value = control.value;
    FocusManager.instance.primaryFocus?.unfocus();
    switch (control.action) {
      case 'go':
      case 'search':
        session.go(value);
      case 'tab':
        session.go(value, clear: true);
      case 'back':
        session.back();
      case 'roles':
        await _chooseRole();
      case 'candidate':
        session.openRole(Role.candidate);
      case 'employer':
        session.openRole(Role.employer);
      case 'save':
        session.toggle(session.saved, value);
      case 'apply':
        if (session.apply(value)) {
          session.go('241:5590');
        } else {
          _notice('You have already applied');
        }
      case 'select':
        session.toggle(session.selections, value);
      case 'quiz-answer':
        session.chooseQuizAnswer(value);
      case 'quiz-submit':
        final answer = session.fields.remove('quiz-answer');
        if (answer == null) {
          _notice('Choose an answer first');
        } else {
          session.go(
            value == '371:10307'
                ? '371:9672'
                : answer == 'early in the sdlc'
                ? '371:9192'
                : '371:9390',
          );
        }
      case 'post-job':
        session.go(value);
        _notice('Job saved for review in this demo');
      case 'signin':
        final email = session.fields['email']?.trim() ?? '';
        final password = session.fields['password'] ?? '';
        final validAccount =
            RegExp(r'^\S+@\S+\.\S+$').hasMatch(email) ||
            RegExp(r'^\+?[\d\- ()]{7,20}$').hasMatch(email);
        if (!validAccount || password.length < 6) {
          _notice('Enter a phone number or email and a six-character password');
        } else {
          await _chooseRole();
        }
      case 'send':
        session.send(session.fields.remove('message') ?? '');
      case 'logout':
        session.fields.clear();
        session.go('110:1259', clear: true);
      case 'notice':
        _notice(value);
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: session,
    builder: (context, _) => PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) session.back();
      },
      child: Scaffold(
        backgroundColor: session.screen.color,
        body: DesignScreenView(
          key: ValueKey(session.screenId),
          session: session,
          onAction: _handle,
        ),
      ),
    ),
  );
}

class _DesignIndex extends StatefulWidget {
  const _DesignIndex({required this.catalog});

  final DesignCatalog catalog;

  @override
  State<_DesignIndex> createState() => _DesignIndexState();
}

class _DesignIndexState extends State<_DesignIndex> {
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final screens = widget.catalog.screens.values
        .where(
          (screen) => ('${screen.role.name} ${screen.title} ${screen.id}')
              .toLowerCase()
              .contains(_query),
        )
        .toList();
    return Scaffold(
      appBar: AppBar(title: const Text('Design screens')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: TextField(
              decoration: const InputDecoration(
                prefixIcon: Icon(Icons.search),
                hintText: 'Search screens',
                border: OutlineInputBorder(),
              ),
              onChanged: (value) =>
                  setState(() => _query = value.toLowerCase()),
            ),
          ),
          Expanded(
            child: ListView.builder(
              itemCount: screens.length,
              itemBuilder: (context, index) {
                final screen = screens[index];
                return ListTile(
                  title: Text(screen.title),
                  subtitle: Text('${screen.role.name} · ${screen.id}'),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => Navigator.pop(context, screen.id),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}
