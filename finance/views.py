import json
from datetime import date, datetime
from collections import defaultdict

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import LoginView
from django.contrib.auth import login
from django.shortcuts import redirect

from .auth_forms import BootstrapAuthenticationForm

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.http import Http404
from django.urls import reverse_lazy
from django.views.generic import TemplateView, CreateView, ListView, UpdateView, DeleteView, FormView

from .models import Category, Transaction
from .forms import CategoryForm, TransactionForm


class CustomLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = BootstrapAuthenticationForm


class OwnerQuerySetMixin(LoginRequiredMixin):
    """Гарантирует, что пользователь видит/правит только свои объекты."""

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(user=self.request.user)

    def get_object(self, queryset=None):
        obj = super().get_object(queryset=queryset)
        if obj.user_id != self.request.user.id:
            raise Http404
        return obj


class SignUpView(FormView):
    template_name = "registration/signup.html"
    form_class = UserCreationForm
    success_url = reverse_lazy("dashboard")

    def form_valid(self, form):
        user = form.save()        # создаём пользователя
        login(self.request, user) # автоматически логиним
        return redirect("dashboard")  # отправляем в кабинет


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "finance/dashboard.html"

    def _parse_date(self, s: str):
        if not s:
            return None
        try:
            return datetime.strptime(s, "%Y-%m-%d").date()
        except ValueError:
            return None

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        date_from = self._parse_date(self.request.GET.get("from"))
        date_to = self._parse_date(self.request.GET.get("to"))

        tx = Transaction.objects.filter(user=user).select_related("category")

        if date_from:
            tx = tx.filter(date__gte=date_from)
        if date_to:
            tx = tx.filter(date__lte=date_to)

        income_total = tx.filter(category__kind=Category.Kind.INCOME).aggregate(s=Sum("amount"))["s"] or 0
        expense_total = tx.filter(category__kind=Category.Kind.EXPENSE).aggregate(s=Sum("amount"))["s"] or 0
        balance = income_total - expense_total

        # Помесячная динамика доходов/расходов (в выбранном периоде)
        by_month = (
            tx.annotate(m=TruncMonth("date"))
              .values("m", "category__kind")
              .annotate(s=Sum("amount"))
              .order_by("m")
        )

        tmp = defaultdict(lambda: {"INCOME": 0, "EXPENSE": 0})
        for row in by_month:
            m = row["m"]
            if m is None:
                continue
            key = m.strftime("%Y-%m")
            tmp[key][row["category__kind"]] = float(row["s"] or 0)

        months = []
        income_series = []
        expense_series = []
        for key in sorted(tmp.keys()):
            months.append(key)
            income_series.append(tmp[key]["INCOME"])
            expense_series.append(tmp[key]["EXPENSE"])

        # Расходы по категориям (в выбранном периоде)
        exp_by_cat = (
            tx.filter(category__kind=Category.Kind.EXPENSE)
              .values("category__name")
              .annotate(s=Sum("amount"))
              .order_by("-s")
        )
        exp_cat_labels = [r["category__name"] for r in exp_by_cat]
        exp_cat_values = [float(r["s"] or 0) for r in exp_by_cat]

        # Данные операций для кликов (в выбранном периоде)
        tx_list = list(
            tx.values(
                "id",
                "date",
                "amount",
                "note",
                "category__name",
                "category__kind",
            ).order_by("-date", "-id")
        )

        # привести к JSON-friendly
        for r in tx_list:
            r["date"] = r["date"].strftime("%Y-%m-%d")
            r["amount"] = float(r["amount"])
            r["category_name"] = r.pop("category__name")
            r["kind"] = r.pop("category__kind")

        ctx.update({
            "income_total": income_total,
            "expense_total": expense_total,
            "balance": balance,

            "date_from": date_from.strftime("%Y-%m-%d") if date_from else "",
            "date_to": date_to.strftime("%Y-%m-%d") if date_to else "",

            "months_json": json.dumps(months, ensure_ascii=False),
            "income_json": json.dumps(income_series, ensure_ascii=False),
            "expense_json": json.dumps(expense_series, ensure_ascii=False),
            "exp_cat_labels_json": json.dumps(exp_cat_labels, ensure_ascii=False),
            "exp_cat_values_json": json.dumps(exp_cat_values, ensure_ascii=False),

            "tx_json": json.dumps(tx_list, ensure_ascii=False),
        })
        return ctx


# Categories

class CategoryListView(LoginRequiredMixin, ListView):
    model = Category
    template_name = "finance/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user).order_by("kind", "name")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = ctx["categories"]
        ctx["income_categories"] = qs.filter(kind=Category.Kind.INCOME)
        ctx["expense_categories"] = qs.filter(kind=Category.Kind.EXPENSE)
        return ctx


class CategoryCreateView(LoginRequiredMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = "finance/category_form.html"
    success_url = reverse_lazy("category_list")

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class CategoryUpdateView(OwnerQuerySetMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = "finance/category_form.html"
    success_url = reverse_lazy("category_list")


class CategoryDeleteView(OwnerQuerySetMixin, DeleteView):
    model = Category
    template_name = "finance/confirm_delete.html"
    success_url = reverse_lazy("category_list")


# Transactions

class TransactionListView(LoginRequiredMixin, ListView):
    model = Transaction
    template_name = "finance/transaction_list.html"
    context_object_name = "transactions"
    paginate_by = 20

    def get_queryset(self):
        return (
            Transaction.objects
            .filter(user=self.request.user)
            .select_related("category")
            .order_by("-date", "-id")
        )


class TransactionCreateView(LoginRequiredMixin, CreateView):
    model = Transaction
    form_class = TransactionForm
    template_name = "finance/transaction_form.html"
    success_url = reverse_lazy("transaction_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.user = self.request.user

        if form.instance.category.user_id != self.request.user.id:
            raise Http404

        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        cat_kind_map = {
            str(c.id): c.kind
            for c in Category.objects.filter(user=self.request.user).only("id", "kind")
        }
        ctx["cat_kind_map_json"] = json.dumps(cat_kind_map, ensure_ascii=False)
        return ctx

class TransactionUpdateView(OwnerQuerySetMixin, UpdateView):
    model = Transaction
    form_class = TransactionForm
    template_name = "finance/transaction_form.html"
    success_url = reverse_lazy("transaction_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        if form.instance.category.user_id != self.request.user.id:
            raise Http404
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        cat_kind_map = {
            str(c.id): c.kind
            for c in Category.objects.filter(user=self.request.user).only("id", "kind")
        }
        ctx["cat_kind_map_json"] = json.dumps(cat_kind_map, ensure_ascii=False)
        return ctx


class TransactionDeleteView(OwnerQuerySetMixin, DeleteView):
    model = Transaction
    template_name = "finance/confirm_delete.html"
    success_url = reverse_lazy("transaction_list")