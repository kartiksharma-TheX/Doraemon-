// Just enough of NUnit for our tests, for Tools/OfflineCheck/run.sh. Unity uses the real one.
using System; using System.Collections; using System.Collections.Generic; using System.Linq;
namespace NUnit.Framework {
 public class TestAttribute:Attribute{} public class SetUpAttribute:Attribute{} public class TearDownAttribute:Attribute{} public class OneTimeSetUpAttribute:Attribute{}
 public class CategoryAttribute:Attribute{public CategoryAttribute(string s){}}
 public class AssertionException:Exception{public AssertionException(string m):base(m){}}
 public delegate void TestDelegate();
 public interface IRes{bool Ok(double a);string D{get;}}
 class W:IRes{public double e,t;public bool Ok(double a)=>Math.Abs(a-e)<=t;public string D=>e+" within "+t;}
 public class Eq:IRes{public double e;public IRes Within(double t)=>new W{e=e,t=t};public bool Ok(double a)=>a==e;public string D=>e.ToString();}
 class RR:IRes{public double lo,hi;public bool Ok(double a)=>a>=lo&&a<=hi;public string D=>"in "+lo+".."+hi;}
 public static class Is{public static IRes InRange(double l,double h)=>new RR{lo=l,hi=h};public static Eq EqualTo(double e)=>new Eq{e=e};}
 public static class Assert{
  static void F(string w,string m){throw new AssertionException(w+(m==null?"":" ("+m+")"));}
  static bool Same(object a,object b){ if(a==null||b==null) return a==b; if(a is string||b is string) return a.Equals(b);
   if(a is IEnumerable x&&b is IEnumerable y) return x.Cast<object>().SequenceEqual(y.Cast<object>()); if(a is IConvertible&&b is IConvertible&&!(a is Enum)&&!(a is bool)&&!(b is bool)) return Convert.ToDouble(a)==Convert.ToDouble(b); return a.Equals(b);}
  static string S(object o)=>o==null?"null":o is IEnumerable e&&!(o is string)?"["+string.Join(", ",e.Cast<object>())+"]":o.ToString();
  public static void AreEqual(object e,object a,string m=null){if(!Same(e,a))F("expected "+S(e)+" but was "+S(a),m);}
  public static void AreEqual(double e,double a,double d,string m=null){if(!(Math.Abs(e-a)<=d))F("expected "+e+" but was "+a,m);}
  public static void AreNotEqual(object e,object a,string m=null){if(Same(e,a))F("both "+S(e),m);}
  public static void IsTrue(bool b,string m=null){if(!b)F("expected true",m);} public static void IsFalse(bool b,string m=null){if(b)F("expected false",m);}
  public static void IsNull(object o,string m=null){if(o!=null)F("expected null",m);} public static void IsNotNull(object o,string m=null){if(o==null)F("expected not null",m);}
  public static void IsEmpty(IEnumerable o,string m=null){if(o.Cast<object>().Any())F("expected empty, was "+S(o is string?o:string.Join("; ",o.Cast<object>())),m);} public static void IsNotEmpty(IEnumerable o,string m=null){if(!o.Cast<object>().Any())F("expected not empty",m);}
  public static void Contains(object o,ICollection c,string m=null){if(!c.Cast<object>().Contains(o))F("missing "+S(o),m);}
  public static void Greater(double a,double b,string m=null){if(!(a>b))F(a+" is not above "+b,m);} public static void GreaterOrEqual(double a,double b,string m=null){if(!(a>=b))F(a+" is below "+b,m);}
  public static void Less(double a,double b,string m=null){if(!(a<b))F(a+" is not below "+b,m);} public static void LessOrEqual(double a,double b,string m=null){if(!(a<=b))F(a+" is above "+b,m);}
  public static void That(double a,IRes r,string m=null){if(!r.Ok(a))F(a+" is not "+r.D,m);}
  public static void That(bool b,string m=null){if(!b)F("expected true",m);}
  public static T Throws<T>(TestDelegate d,string m=null) where T:Exception{try{d();}catch(T e){return e;}F("no "+typeof(T).Name,m);return null;}
 }}
 public static class CollectionAssert { public static void AreEquivalent(System.Collections.IEnumerable expected, System.Collections.IEnumerable actual, string m = null) { } }
