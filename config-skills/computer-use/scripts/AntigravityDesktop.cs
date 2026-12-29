using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Automation;

public static class AntigravityDesktop {
    private delegate bool EnumCallback(IntPtr hwnd, IntPtr data);

    [StructLayout(LayoutKind.Sequential)]
    public struct Rect {
        public int Left, Top, Right, Bottom;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct Point {
        public int X, Y;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct MouseInput {
        public int X, Y;
        public uint Data, Flags, Time;
        public UIntPtr Extra;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct KeyInput {
        public ushort Key, Scan;
        public uint Flags, Time;
        public UIntPtr Extra;
    }

    [StructLayout(LayoutKind.Explicit)]
    private struct InputValue {
        [FieldOffset(0)] public MouseInput Mouse;
        [FieldOffset(0)] public KeyInput Key;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct Input {
        public uint Type;
        public InputValue Value;
    }

    public sealed class ControlBounds {
        public int x { get; set; }
        public int y { get; set; }
        public int width { get; set; }
        public int height { get; set; }
    }

    public sealed class ControlInfo {
        public string name { get; set; }
        public string type { get; set; }
        public bool enabled { get; set; }
        public bool offscreen { get; set; }
        public ControlBounds bounds { get; set; }
    }

    public sealed class InspectResult {
        public ControlInfo[] controls { get; set; }
        public ControlInfo focused { get; set; }
        public string accessibility_error { get; set; }
    }

    public sealed class WindowBounds {
        public int x { get; set; }
        public int y { get; set; }
        public int width { get; set; }
        public int height { get; set; }
    }

    public sealed class WindowTarget {
        public long hwnd { get; set; }
        public int pid { get; set; }
        public string application { get; set; }
        public string title { get; set; }
        public bool foreground { get; set; }
        public WindowBounds bounds { get; set; }
        public string observation { get; set; }
    }

    private sealed class QueueItem {
        public AutomationElement Element;
        public int Level;
    }

    private static readonly Regex WhitespaceRegex = new Regex(@"\s+", RegexOptions.Compiled);

    [DllImport("user32.dll")] private static extern bool EnumWindows(EnumCallback action, IntPtr data);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    private static extern int GetWindowText(IntPtr hwnd, StringBuilder title, int capacity);
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr hwnd, out int pid);
    [DllImport("user32.dll")] private static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] private static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] private static extern bool IsIconic(IntPtr hwnd);
    [DllImport("user32.dll")] private static extern bool ShowWindowAsync(IntPtr hwnd, int action);
    [DllImport("user32.dll")] private static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("user32.dll")] private static extern IntPtr WindowFromPoint(Point point);
    [DllImport("user32.dll")] private static extern IntPtr GetAncestor(IntPtr hwnd, uint flags);
    [DllImport("user32.dll", SetLastError = true)] private static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll", SetLastError = true)]
    private static extern uint SendInput(uint count, Input[] inputs, int size);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool IsHungAppWindow(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out Rect rect);

    public static void UsePhysicalPixels() {
        try { SetProcessDpiAwarenessContext(new IntPtr(-4)); }
        catch (EntryPointNotFoundException) { SetProcessDPIAware(); }
    }

    public static IntPtr[] Windows() {
        var handles = new List<IntPtr>();
        EnumWindows(delegate(IntPtr handle, IntPtr unused) {
            if (IsWindowVisible(handle)) handles.Add(handle);
            return true;
        }, IntPtr.Zero);
        return handles.ToArray();
    }

    public static string Title(IntPtr hwnd) {
        var title = new StringBuilder(1024);
        GetWindowText(hwnd, title, title.Capacity);
        return title.ToString();
    }

    public static int Pid(IntPtr hwnd) {
        int pid;
        GetWindowThreadProcessId(hwnd, out pid);
        return pid;
    }

    public static WindowTarget[] ListTargets(string titleFilter, string[] restrictedApps) {
        var restricted = new HashSet<string>(restrictedApps ?? new string[0], StringComparer.OrdinalIgnoreCase);
        var fg = GetForegroundWindow();
        var results = new List<WindowTarget>();
        var pidNames = new Dictionary<int, string>();
        bool hasFilter = !string.IsNullOrEmpty(titleFilter);

        foreach (IntPtr handle in Windows()) {
            string windowTitle = Title(handle);
            if (string.IsNullOrEmpty(windowTitle)) continue;
            if (hasFilter && windowTitle.IndexOf(titleFilter, StringComparison.OrdinalIgnoreCase) < 0) continue;

            int pid = Pid(handle);
            string appName;
            if (!pidNames.TryGetValue(pid, out appName)) {
                try {
                    appName = Process.GetProcessById(pid).ProcessName;
                } catch {
                    continue;
                }
                pidNames[pid] = appName;
            }

            if (restricted.Contains(appName)) continue;
            if (string.Equals(appName, "explorer", StringComparison.OrdinalIgnoreCase) &&
                string.Equals(windowTitle, "Run", StringComparison.Ordinal)) continue;

            Rect nativeRect;
            if (!GetWindowRect(handle, out nativeRect)) continue;
            int width = nativeRect.Right - nativeRect.Left;
            int height = nativeRect.Bottom - nativeRect.Top;
            long hwndVal = handle.ToInt64();

            results.Add(new WindowTarget {
                hwnd = hwndVal,
                pid = pid,
                application = appName,
                title = windowTitle,
                foreground = (fg == handle),
                bounds = new WindowBounds { x = nativeRect.Left, y = nativeRect.Top, width = width, height = height },
                observation = string.Format("{0}:{1}:{2}:{3}:{4}:{5}", hwndVal, pid, nativeRect.Left, nativeRect.Top, width, height)
            });
        }
        return results.ToArray();
    }

    private static ControlInfo ReadCachedControl(AutomationElement el, int winX, int winY) {
        var props = el.Cached;
        string label;
        if (props.IsPassword) {
            label = "[password field]";
        } else {
            string raw = props.Name ?? string.Empty;
            string clean = WhitespaceRegex.Replace(raw, " ").Trim();
            label = clean.Length > 140 ? clean.Substring(0, 140) : clean;
        }
        System.Windows.Rect r = props.BoundingRectangle;
        ControlBounds controlBounds = null;
        if (!r.IsEmpty) {
            controlBounds = new ControlBounds {
                x = (int)(r.X - winX),
                y = (int)(r.Y - winY),
                width = (int)r.Width,
                height = (int)r.Height
            };
        }
        return new ControlInfo {
            name = label,
            type = props.ControlType != null ? props.ControlType.ProgrammaticName : string.Empty,
            enabled = props.IsEnabled,
            offscreen = props.IsOffscreen,
            bounds = controlBounds
        };
    }

    public static InspectResult FastInspect(IntPtr hwnd, int winX, int winY, int pid, bool foreground, int depth, int maxControls) {
        var controls = new List<ControlInfo>(maxControls);
        ControlInfo focused = null;
        string uiaError = null;

        try {
            var cache = new CacheRequest();
            cache.Add(AutomationElement.NameProperty);
            cache.Add(AutomationElement.ControlTypeProperty);
            cache.Add(AutomationElement.IsEnabledProperty);
            cache.Add(AutomationElement.IsOffscreenProperty);
            cache.Add(AutomationElement.IsPasswordProperty);
            cache.Add(AutomationElement.BoundingRectangleProperty);
            cache.Add(AutomationElement.ProcessIdProperty);
            cache.TreeScope = TreeScope.Element;

            var root = AutomationElement.FromHandle(hwnd).GetUpdatedCache(cache);
            var walker = TreeWalker.ControlViewWalker;
            var queue = new Queue<QueueItem>(maxControls);
            queue.Enqueue(new QueueItem { Element = root, Level = 0 });

            while (queue.Count > 0 && controls.Count < maxControls) {
                var item = queue.Dequeue();
                controls.Add(ReadCachedControl(item.Element, winX, winY));
                if (item.Level >= depth) continue;

                AutomationElement child = walker.GetFirstChild(item.Element, cache);
                while (child != null && (queue.Count + controls.Count) < maxControls) {
                    queue.Enqueue(new QueueItem { Element = child, Level = item.Level + 1 });
                    child = walker.GetNextSibling(child, cache);
                }
            }

            if (foreground) {
                var focusRaw = AutomationElement.FocusedElement;
                if (focusRaw != null) {
                    var focusEl = focusRaw.GetUpdatedCache(cache);
                    if (focusEl.Cached.ProcessId == pid) {
                        focused = ReadCachedControl(focusEl, winX, winY);
                    }
                }
            }
        } catch (Exception ex) {
            uiaError = ex.Message;
        }

        return new InspectResult {
            controls = controls.ToArray(),
            focused = focused,
            accessibility_error = uiaError
        };
    }

    public static bool IsFocusedElementPassword() {
        var field = AutomationElement.FocusedElement;
        return field != null && field.Current.IsPassword;
    }

    public static bool Focus(IntPtr hwnd) {
        if (IsIconic(hwnd)) ShowWindowAsync(hwnd, 9);
        return SetForegroundWindow(hwnd);
    }

    private static void Send(Input[] inputs) {
        if (SendInput((uint)inputs.Length, inputs, Marshal.SizeOf(typeof(Input))) != inputs.Length)
            throw new InvalidOperationException("Windows did not accept all input. Check focus and permissions.");
    }

    private static Input Mouse(uint flags) {
        var input = new Input();
        input.Value.Mouse.Flags = flags;
        return input;
    }

    public static void Click(IntPtr hwnd, int x, int y) {
        var point = new Point { X = x, Y = y };
        if (GetForegroundWindow() != hwnd || GetAncestor(WindowFromPoint(point), 2) != hwnd)
            throw new InvalidOperationException("The selected point is covered or outside the target window.");
        if (!SetCursorPos(x, y)) throw new Win32Exception();
        if (GetForegroundWindow() != hwnd || GetAncestor(WindowFromPoint(point), 2) != hwnd)
            throw new InvalidOperationException("The target changed before the click.");
        Send(new[] { Mouse(2), Mouse(4) });
    }

    private static Input Key(ushort vk, ushort scan, uint flags) {
        var input = new Input { Type = 1 };
        input.Value.Key = new KeyInput { Key = vk, Scan = scan, Flags = flags };
        return input;
    }

    public static void TypeText(string text) {
        var inputs = new List<Input>(text.Length * 2);
        foreach (char character in text) {
            inputs.Add(Key(0, character, 4));
            inputs.Add(Key(0, character, 6));
        }
        Send(inputs.ToArray());
    }

    public static void Press(ushort vk, ushort modifier) {
        var inputs = new List<Input>();
        uint extended = (vk >= 0x21 && vk <= 0x28) || vk == 0x2e ? 1u : 0u;
        if (modifier != 0) inputs.Add(Key(modifier, 0, 0));
        inputs.Add(Key(vk, 0, extended));
        inputs.Add(Key(vk, 0, extended | 2));
        if (modifier != 0) inputs.Add(Key(modifier, 0, 2));
        Send(inputs.ToArray());
    }
}
