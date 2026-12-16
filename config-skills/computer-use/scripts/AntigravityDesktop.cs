using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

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

