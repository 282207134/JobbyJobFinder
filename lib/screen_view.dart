import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import 'design.dart';
import 'session.dart';

class DesignScreenView extends StatefulWidget {
  const DesignScreenView({
    super.key,
    required this.session,
    required this.onAction,
  });

  final JobbySession session;
  final ValueChanged<DesignControl> onAction;

  @override
  State<DesignScreenView> createState() => _DesignScreenViewState();
}

class _DesignScreenViewState extends State<DesignScreenView> {
  bool _showPassword = false;
  int _messageRevision = 0;
  final _scroll = ScrollController();

  DesignScreen get screen => widget.session.screen;

  void _activate(DesignControl control) {
    if (control.action == 'password') {
      setState(() => _showPassword = !_showPassword);
      return;
    }
    widget.onAction(control);
    if (control.action == 'send') {
      setState(() => _messageRevision++);
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) {
          _scroll.animateTo(
            _scroll.position.maxScrollExtent,
            duration: const Duration(milliseconds: 180),
            curve: Curves.easeOut,
          );
        }
      });
    }
  }

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  Widget _control(DesignControl control) {
    final isField = control.action == 'field';
    final selected = switch (control.action) {
      'save' => widget.session.saved.contains(control.value),
      'select' => widget.session.selections.contains(control.value),
      'apply' => widget.session.applied.contains(control.value),
      'quiz-answer' => widget.session.fields['quiz-answer'] == control.value,
      _ => false,
    };
    final decoration = selected
        ? Align(
            alignment: Alignment.centerRight,
            child: Container(
              padding: const EdgeInsets.all(5),
              decoration: const BoxDecoration(
                color: Color(0xfff2eaff),
                shape: BoxShape.circle,
              ),
              child: Icon(
                control.action == 'save' ? Icons.bookmark : Icons.check_rounded,
                color: const Color(0xff5c0dda),
                size: 15,
              ),
            ),
          )
        : null;
    return Positioned.fromRect(
      rect: control.bounds,
      child: isField
          ? _DesignField(
              key: ValueKey(
                control.value == 'message' ? _messageRevision : control.bounds,
              ),
              control: control,
              initial: widget.session.fields[control.value] ?? '',
              obscure: control.value.contains('password') && !_showPassword,
              onChanged: (value) =>
                  widget.session.fields[control.value] = value,
              onSubmitted:
                  control.value == 'search' &&
                      screen.role == Role.candidate &&
                      screen.title.startsWith('Job - Search')
                  ? (_) => widget.session.go('323:10330')
                  : null,
            )
          : Semantics(
              button: true,
              label: control.label,
              onTap: () => _activate(control),
              selected: selected ? true : null,
              child: GestureDetector(
                excludeFromSemantics: true,
                behavior: HitTestBehavior.opaque,
                onTap: () => _activate(control),
                child: decoration ?? const SizedBox.expand(),
              ),
            ),
    );
  }

  Widget _asset(String asset, double height) => SvgPicture.asset(
    'assets/design/$asset',
    width: 375,
    height: height,
    fit: BoxFit.fill,
    excludeFromSemantics: true,
  );

  Widget _body(double height) {
    final tail = screen.title == 'Chat - Detail'
        ? widget.session.messages[screen.role] ?? const <String>[]
        : const <String>[];
    return Column(
      children: [
        SizedBox(
          width: 375,
          height: screen.height,
          child: Stack(
            children: [
              Positioned.fill(child: _asset(screen.asset, screen.height)),
              for (final control in screen.controls)
                if (!control.footer) _control(control),
            ],
          ),
        ),
        if (tail.isNotEmpty)
          for (final message in tail)
            Align(
              alignment: Alignment.centerRight,
              child: Container(
                margin: const EdgeInsets.fromLTRB(70, 5, 16, 5),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xff5c0dda),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  message,
                  style: const TextStyle(color: Colors.white),
                ),
              ),
            ),
        if (height > screen.height) SizedBox(height: height - screen.height),
      ],
    );
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, limits) {
      final width = math.min(440.0, limits.maxWidth);
      final scale = width / 375;
      final viewport = limits.maxHeight / scale;
      final keyboard = MediaQuery.viewInsetsOf(context).bottom > 0;
      final footerHeight = keyboard ? 0.0 : screen.footerHeight;
      final available = math.max(1.0, viewport - footerHeight);
      return Align(
        alignment: Alignment.topCenter,
        child: SizedBox(
          width: width,
          height: limits.maxHeight,
          child: FittedBox(
            alignment: Alignment.topCenter,
            fit: BoxFit.contain,
            child: SizedBox(
              width: 375,
              height: viewport,
              child: Column(
                children: [
                  SizedBox(
                    width: 375,
                    height: available,
                    child: SingleChildScrollView(
                      key: PageStorageKey(screen.id),
                      controller: _scroll,
                      keyboardDismissBehavior:
                          ScrollViewKeyboardDismissBehavior.onDrag,
                      child: _body(available),
                    ),
                  ),
                  if (footerHeight > 0)
                    SizedBox(
                      width: 375,
                      height: footerHeight,
                      child: Stack(
                        children: [
                          Positioned.fill(
                            child: _asset(screen.footer!, footerHeight),
                          ),
                          for (final control in screen.controls)
                            if (control.footer) _control(control),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
      );
    },
  );
}

class _DesignField extends StatefulWidget {
  const _DesignField({
    super.key,
    required this.control,
    required this.initial,
    required this.onChanged,
    required this.obscure,
    this.onSubmitted,
  });

  final DesignControl control;
  final String initial;
  final ValueChanged<String> onChanged;
  final bool obscure;
  final ValueChanged<String>? onSubmitted;

  @override
  State<_DesignField> createState() => _DesignFieldState();
}

class _DesignFieldState extends State<_DesignField> {
  late final _controller = TextEditingController(text: widget.initial);
  final _focus = FocusNode();

  @override
  void initState() {
    super.initState();
    _focus.addListener(_focusChanged);
  }

  void _focusChanged() {
    setState(() {});
    if (_focus.hasFocus) {
      Scrollable.ensureVisible(
        context,
        alignmentPolicy: ScrollPositionAlignmentPolicy.keepVisibleAtEnd,
        duration: const Duration(milliseconds: 160),
      );
    }
  }

  @override
  void dispose() {
    _focus.dispose();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final active = _focus.hasFocus || _controller.text.isNotEmpty;
    final value = widget.control.value;
    final keyboard = switch (value) {
      'email' => TextInputType.emailAddress,
      'phone' => TextInputType.phone,
      'otp' => TextInputType.number,
      _ => TextInputType.text,
    };
    return Semantics(
      label: widget.control.label,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: active ? Colors.white : Colors.transparent,
          borderRadius: BorderRadius.circular(4),
        ),
        child: TextField(
          controller: _controller,
          focusNode: _focus,
          obscureText: widget.obscure,
          keyboardType: keyboard,
          autocorrect: !widget.obscure,
          maxLines: 1,
          textInputAction: widget.onSubmitted != null
              ? TextInputAction.search
              : null,
          onSubmitted: widget.onSubmitted,
          onChanged: (text) {
            widget.onChanged(text);
            setState(() {});
          },
          style: const TextStyle(fontSize: 14, color: Color(0xff0c1428)),
          textAlignVertical: TextAlignVertical.center,
          decoration: InputDecoration(
            border: InputBorder.none,
            isDense: true,
            contentPadding: EdgeInsets.zero,
            hintText: active ? widget.control.label : null,
            hintStyle: const TextStyle(fontSize: 12, color: Color(0xff6c7893)),
          ),
        ),
      ),
    );
  }
}
