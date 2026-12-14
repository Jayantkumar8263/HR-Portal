def fairlearn_demographic_parity(X_train,y_train,X_test,sensitive_train):
    try:
        from fairlearn.reductions import ExponentiatedGradient,DemographicParity
        from sklearn.linear_model import LogisticRegression
    except ImportError as exc:
        raise RuntimeError("Fairlearn is optional. Install it with: pip install fairlearn") from exc
    mitigator=ExponentiatedGradient(LogisticRegression(max_iter=1500),constraints=DemographicParity())
    mitigator.fit(X_train,y_train,sensitive_features=sensitive_train)
    return mitigator,mitigator.predict(X_test)
